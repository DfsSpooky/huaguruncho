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


# ----------------------------------------------------------------------
# Studio interactivo: geometría de enlaces y API JSON
# ----------------------------------------------------------------------
import io
import json

from django.core.files.uploadedfile import SimpleUploadedFile

from apps.tourism.services.route_studio import (
    auto_order_scenes,
    link_consecutive_scenes,
    navigation_angles,
)


def jpeg(name='Mirador_Cumbre.jpg'):
    from PIL import Image
    buf = io.BytesIO()
    Image.new('RGB', (64, 32), (40, 120, 200)).save(buf, 'JPEG')
    return SimpleUploadedFile(name, buf.getvalue(), content_type='image/jpeg')


class NavigationGeometryTests(TestCase):
    def setUp(self):
        self.route = Route.objects.create(
            name='Ruta Geo', description='x', distance_km=2.2,
            estimated_duration_minutes=60, geojson_track=TRACK,
        )

    def _scene(self, seq, lat, lng, **kw):
        return TourScene.objects.create(route=self.route, title=f'S{seq}', sequence=seq, latitude=lat, longitude=lng, **kw)

    def test_yaw_points_to_target_relative_to_heading(self):
        src = self._scene(1, -10.59, -75.95)
        east = self._scene(2, -10.59, -75.949)
        self.assertAlmostEqual(navigation_angles(src, east)['yaw'], 90, delta=1)
        src.heading = 90
        self.assertAlmostEqual(navigation_angles(src, east)['yaw'], 0, delta=1)
        # Al llegar, el visitante sigue mirando en la dirección de la marcha
        self.assertAlmostEqual(navigation_angles(src, east)['target_yaw'], 90, delta=1)

    def test_link_consecutive_scenes_creates_round_trip_arrows(self):
        s1 = self._scene(1, -10.60, -75.95)
        s2 = self._scene(2, -10.59, -75.95)
        link_consecutive_scenes(self.route)
        link_consecutive_scenes(self.route)  # idempotente
        forward = Hotspot.objects.get(source_scene=s1, target_scene=s2)
        back = Hotspot.objects.get(source_scene=s2, target_scene=s1)
        self.assertAlmostEqual(forward.yaw, 0, delta=1)              # s2 está al norte
        self.assertAlmostEqual(abs(back.yaw), 180, delta=1)
        self.assertEqual(Hotspot.objects.filter(type='navigation').count(), 2)

    def test_auto_order_follows_track(self):
        north = self._scene(1, -10.581, -75.95)
        south = self._scene(2, -10.599, -75.95)
        middle = self._scene(3, -10.59, -75.95)
        order = auto_order_scenes(self.route)
        self.assertEqual(order, [str(south.uuid), str(middle.uuid), str(north.uuid)])
        self.route.geojson_track = None
        self.route.save()
        self.assertIsNone(auto_order_scenes(self.route))


class StudioJsonApiTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.admin = User.objects.create_superuser(email='studio-api@test.pe', password='x-test-pass-1')
        self.client.force_login(self.admin)
        self.route = Route.objects.create(
            name='Ruta API', description='x', distance_km=2.2,
            estimated_duration_minutes=60, geojson_track=TRACK, is_active=False,
        )
        self.s1 = TourScene.objects.create(route=self.route, title='A', sequence=1, latitude=-10.60, longitude=-75.95,
                                           description='Texto A', heading=0)
        self.s2 = TourScene.objects.create(route=self.route, title='B', sequence=2, latitude=-10.59, longitude=-75.95)
        self.nav = Hotspot.objects.create(source_scene=self.s1, target_scene=self.s2, type='navigation', title='Ir', yaw=0)

    def url(self, name, *args):
        return reverse(f'admin:tourism_route_{name}', args=[self.route.pk, *args])

    def post(self, name, data, *args):
        return self.client.post(self.url(name, *args), json.dumps(data), content_type='application/json')

    def test_requires_post_and_login(self):
        self.assertEqual(self.client.get(self.url('publish')).status_code, 405)
        self.client.logout()
        self.assertEqual(self.post('publish', {'published': True}).status_code, 302)

    def test_studio_data_works_for_draft_route(self):
        data = self.client.get(self.url('studio_data')).json()
        self.assertFalse(data['route']['is_active'])
        self.assertEqual([s['title'] for s in data['scenes']], ['A', 'B'])

    def test_patch_scene_returns_previous_and_reorients_arrows(self):
        res = self.post('patch_scene', {'title': ' Mirador ', 'heading': 90}, self.s1.uuid)
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body['scene']['title'], 'Mirador')
        self.assertEqual(body['previous'], {'title': 'A', 'heading': 0.0})
        self.nav.refresh_from_db()
        self.assertAlmostEqual(abs(self.nav.yaw), 90, delta=1)  # s2 al norte, mirando al este
        self.s1.refresh_from_db()
        self.assertEqual(self.s1.description, 'Texto A')  # campos no enviados intactos

    def test_patch_scene_validates_values(self):
        self.assertEqual(self.post('patch_scene', {'title': ''}, self.s1.uuid).status_code, 400)
        self.assertEqual(self.post('patch_scene', {'latitude': 'abc'}, self.s1.uuid).status_code, 400)

    def test_patch_hotspot_moves_it(self):
        res = self.post('patch_hotspot', {'yaw': 45.5, 'pitch': -10}, self.nav.uuid)
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()['previous']['yaw'], 0)
        self.nav.refresh_from_db()
        self.assertEqual((self.nav.yaw, self.nav.pitch), (45.5, -10.0))

    def test_reorder_and_auto_order(self):
        res = self.post('reorder_scenes', {'order': [str(self.s2.uuid), str(self.s1.uuid)]})
        self.assertEqual(res.status_code, 200)
        self.s2.refresh_from_db()
        self.assertEqual(self.s2.sequence, 1)
        self.assertEqual(self.post('reorder_scenes', {'order': 'x'}).status_code, 400)

        data = self.post('auto_order', {}).json()
        self.assertTrue(data['changed'])
        self.assertEqual(data['order'], [str(self.s1.uuid), str(self.s2.uuid)])
        self.assertEqual(data['previous'], [str(self.s2.uuid), str(self.s1.uuid)])

    def test_upload_scene_creates_next_stop(self):
        res = self.client.post(self.url('upload_scene'), {'panorama_image': jpeg(), 'latitude': '-10,585', 'longitude': '-75.95'})
        self.assertEqual(res.status_code, 201, res.content)
        body = res.json()
        self.assertTrue(body['has_gps'])
        self.assertEqual(body['scene']['title'], 'Mirador Cumbre')
        self.assertEqual(body['scene']['sequence'], 3)
        bad = self.client.post(self.url('upload_scene'), {'panorama_image': SimpleUploadedFile('a.txt', b'x', content_type='text/plain')})
        self.assertEqual(bad.status_code, 400)

    def test_publish_toggles_route(self):
        self.assertEqual(self.post('publish', {'published': True}).json(), {'published': True})
        self.route.refresh_from_db()
        self.assertTrue(self.route.is_active)
        self.assertEqual(self.post('publish', {}).status_code, 400)

    def test_orient_links(self):
        self.nav.yaw = 123
        self.nav.save()
        self.assertEqual(self.post('orient_links', {}).status_code, 200)
        self.nav.refresh_from_db()
        self.assertAlmostEqual(self.nav.yaw, 0, delta=1)

    def test_update_scene_form_keeps_fields_not_sent(self):
        Hotspot.objects.filter(pk=self.nav.pk).update(yaw=0)
        TourScene.objects.filter(pk=self.s1.pk).update(heading=33)
        res = self.client.post(self.url('update_scene', self.s1.uuid), {'latitude': '-10.6', 'longitude': '-75.95'})
        self.assertLess(res.status_code, 400)
        self.s1.refresh_from_db()
        self.assertEqual(self.s1.heading, 33)
        self.assertEqual(self.s1.description, 'Texto A')
