from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.offline_packages.services import update_or_create_offline_package
from apps.tourism.models import Hotspot, Route, TourScene
from apps.tourism.services.route_studio import altitude_from_track, fill_missing_altitudes, route_health

# Sendero recto norte-sur de ~2,2 km que sube de 4000 a 4200 m
TRACK = {
    'type': 'Feature',
    'geometry': {
        'type': 'LineString',
        'coordinates': [[-75.95, -10.60, 4000.0], [-75.95, -10.58, 4200.0]],
    },
}


def codes(health, scene=None):
    return {i['code'] for i in health['issues'] if scene is None or i['scene_uuid'] == str(scene.uuid)}


class AltitudeFromTrackTests(TestCase):
    def setUp(self):
        self.route = Route.objects.create(
            name='Ruta GPX', description='x', distance_km=2.2,
            estimated_duration_minutes=60, geojson_track=TRACK,
        )

    def test_interpolates_altitude_along_segment(self):
        self.assertEqual(altitude_from_track(self.route, -10.59, -75.95), 4100)
        self.assertEqual(altitude_from_track(self.route, -10.59, -75.951), 4100)  # ~110 m al lado

    def test_ignores_points_far_from_track(self):
        self.assertIsNone(altitude_from_track(self.route, -10.59, -75.97))  # ~2,2 km
        self.assertIsNone(altitude_from_track(self.route, None, -75.95))

    def test_track_without_elevation_returns_none(self):
        self.route.geojson_track = {'type': 'LineString', 'coordinates': [[-75.95, -10.60], [-75.95, -10.58]]}
        self.assertIsNone(altitude_from_track(self.route, -10.59, -75.95))

    def test_scene_save_fills_missing_altitude_but_keeps_manual_value(self):
        auto = TourScene.objects.create(route=self.route, title='A', sequence=1, latitude=-10.59, longitude=-75.95)
        manual = TourScene.objects.create(
            route=self.route, title='B', sequence=2, latitude=-10.59, longitude=-75.95, altitude_masl=3999,
        )
        self.assertEqual(auto.altitude_masl, 4100)
        self.assertEqual(manual.altitude_masl, 3999)

    def test_fill_missing_altitudes_updates_existing_scenes_and_invalidates_package(self):
        scene = TourScene.objects.create(route=self.route, title='A', sequence=1, latitude=-10.59, longitude=-75.95)
        TourScene.objects.filter(pk=scene.pk).update(altitude_masl=None)
        package = update_or_create_offline_package(self.route)

        self.assertEqual(fill_missing_altitudes(self.route), 1)
        scene.refresh_from_db()
        self.route.refresh_from_db()
        self.assertEqual(scene.altitude_masl, 4100)
        self.assertGreater(self.route.updated_at, package.updated_at)


class RouteHealthTests(TestCase):
    def setUp(self):
        self.route = Route.objects.create(
            name='Ruta Salud', description='x', distance_km=2.2,
            estimated_duration_minutes=60, geojson_track=TRACK,
        )

    def _scene(self, seq, **kw):
        kw.setdefault('latitude', -10.59)
        kw.setdefault('longitude', -75.95)
        return TourScene.objects.create(route=self.route, title=f'S{seq}', sequence=seq, **kw)

    def test_route_without_scenes_is_an_error(self):
        health = route_health(self.route)
        self.assertEqual(health['status'], 'error')
        self.assertIn('no_scenes', codes(health))

    def test_detects_navigation_problems(self):
        s1, s2, s3 = self._scene(1), self._scene(2), self._scene(3)
        inactive = self._scene(4, is_active=False)
        Hotspot.objects.create(source_scene=s1, target_scene=s2, type='navigation', title='Ir a 2')
        Hotspot.objects.create(source_scene=s2, target_scene=inactive, type='navigation', title='Ir a inactiva')
        Hotspot.objects.create(source_scene=s2, target_scene=None, type='navigation', title='Sin destino')
        Hotspot.objects.create(source_scene=s3, target_scene=s1, type='navigation', title='Volver')
        Hotspot.objects.create(source_scene=s1, type='photo_poi', title='Foto vacía')

        health = route_health(self.route)
        self.assertIn('nav_to_inactive', codes(health, s2))
        self.assertIn('nav_without_target', codes(health, s2))
        self.assertIn('dead_end', codes(health, s2))
        self.assertIn('unreachable', codes(health, s3))
        self.assertIn('photo_without_image', codes(health, s1))
        self.assertIn('missing_panorama', codes(health, s1))
        self.assertEqual(health['status'], 'error')
        self.assertEqual(health['issues'][0]['level'], 'error')

    def test_reports_fillable_and_far_scenes(self):
        near = self._scene(1)
        TourScene.objects.filter(pk=near.pk).update(altitude_masl=None)
        far = self._scene(2, longitude=-75.99)
        no_gps = self._scene(3, latitude=None, longitude=None)

        health = route_health(self.route)
        self.assertEqual(health['fillable_altitudes'], 1)
        self.assertIn('missing_altitude', codes(health, near))
        self.assertIn('far_from_track', codes(health, far))
        self.assertIn('missing_gps', codes(health, no_gps))


class StudioAdminEndpointsTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.admin = User.objects.create_superuser(email='studio@test.pe', password='x-test-pass-1')
        self.route = Route.objects.create(
            name='Ruta Admin', description='x', distance_km=2.2,
            estimated_duration_minutes=60, geojson_track=TRACK,
        )
        scene = TourScene.objects.create(route=self.route, title='A', sequence=1, latitude=-10.59, longitude=-75.95)
        TourScene.objects.filter(pk=scene.pk).update(altitude_masl=None)
        self.health_url = reverse('admin:tourism_route_studio_health', args=[self.route.pk])
        self.fill_url = reverse('admin:tourism_route_fill_altitudes', args=[self.route.pk])

    def test_endpoints_require_admin_login(self):
        self.assertEqual(self.client.get(self.health_url).status_code, 302)
        self.assertEqual(self.client.post(self.fill_url).status_code, 302)

    def test_health_and_fill_altitudes(self):
        self.client.force_login(self.admin)
        health = self.client.get(self.health_url).json()
        self.assertEqual(health['fillable_altitudes'], 1)

        self.assertEqual(self.client.get(self.fill_url).status_code, 405)
        data = self.client.post(self.fill_url).json()
        self.assertEqual(data['updated'], 1)
        self.assertEqual(data['health']['fillable_altitudes'], 0)
