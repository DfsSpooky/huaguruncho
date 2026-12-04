"""
Mantiene `Route.updated_at` al día cuando cambian sus escenas 360°, hotspots o POIs.

El paquete offline (manifiesto JSON y ZIP) se regenera cuando la ruta es más
reciente que el paquete, así que cualquier edición desde el Studio o el admin
invalida automáticamente lo que descargará la app móvil.
"""
from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver
from django.utils import timezone

from .models import Hotspot, PointOfInterest, Route, TourScene


def _touch_routes(*route_ids):
    ids = {rid for rid in route_ids if rid}
    if ids:
        Route.objects.filter(pk__in=ids).update(updated_at=timezone.now())


@receiver(post_save, sender=TourScene)
@receiver(post_delete, sender=TourScene)
def touch_route_on_scene_change(sender, instance, **kwargs):
    _touch_routes(instance.route_id)


@receiver(post_save, sender=Hotspot)
@receiver(post_delete, sender=Hotspot)
def touch_route_on_hotspot_change(sender, instance, **kwargs):
    scene_ids = {instance.source_scene_id, instance.target_scene_id} - {None}
    route_ids = TourScene.objects.filter(pk__in=scene_ids).values_list('route_id', flat=True)
    _touch_routes(*route_ids)


@receiver(post_save, sender=PointOfInterest)
@receiver(post_delete, sender=PointOfInterest)
def touch_route_on_poi_change(sender, instance, **kwargs):
    _touch_routes(instance.route_id)
