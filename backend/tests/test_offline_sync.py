from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from apps.offline_packages.models import OfflinePackage
from apps.offline_packages.services import update_or_create_offline_package
from apps.tourism.models import Hotspot, Route, TourScene


class OfflineManifestSyncTests(TestCase):
    """El manifiesto offline y el listado deben reflejar las ediciones del Studio."""

    def setUp(self):
        self.client = APIClient()
        self.route = Route.objects.create(
            name='Ruta Sync', description='x', distance_km=5,
            estimated_duration_minutes=60, is_active=True,
        )
        self.s1 = TourScene.objects.create(route=self.route, title='S1', sequence=1)
        self.s2 = TourScene.objects.create(route=self.route, title='S2', sequence=2)
        self.hotspot = Hotspot.objects.create(
            source_scene=self.s1, target_scene=self.s2,
            type=Hotspot.HotspotType.NAVIGATION, yaw=10, title='Ir a S2',
        )
        self.package = update_or_create_offline_package(self.route)
        self.url = reverse('api-v1:offline_packages:route-offline-package', kwargs={'uuid': self.route.uuid})

    def _manifest_hotspots(self, response):
        return [h for s in response.data['manifest']['scenes'] for h in s['hotspots']]

    def test_manifest_regenerates_after_hotspot_edit(self):
        self.hotspot.yaw = 123.0
        self.hotspot.target_yaw = 45.0
        self.hotspot.save()

        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        h = self._manifest_hotspots(response)[0]
        self.assertEqual(h['yaw'], 123.0)
        self.assertEqual(h['target_yaw'], 45.0)
        self.assertGreater(OfflinePackage.objects.get(route=self.route).version, self.package.version)

    def test_manifest_regenerates_after_hotspot_delete(self):
        self.hotspot.delete()
        response = self.client.get(self.url)
        self.assertEqual(self._manifest_hotspots(response), [])

    def test_manifest_not_regenerated_without_changes(self):
        self.client.get(self.url)
        self.assertEqual(OfflinePackage.objects.get(route=self.route).version, self.package.version)

    def test_scenes_count_and_detail_ignore_inactive_scenes(self):
        self.s2.is_active = False
        self.s2.save()

        listing = self.client.get(reverse('api-v1:tourism:routes-list'))
        self.assertEqual(listing.data['results'][0]['scenes_count'], 1)

        detail = self.client.get(reverse('api-v1:tourism:routes-detail', kwargs={'uuid': self.route.uuid}))
        self.assertEqual([s['title'] for s in detail.data['scenes']], ['S1'])
        self.assertEqual(detail.data['scenes_count'], 1)
