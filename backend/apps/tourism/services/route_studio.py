"""
Herramientas del Tour 360 Studio: altitud desde el GPX y diagnóstico de salud de una ruta.
"""
import math
from collections import deque

# Distancia máxima (m) entre una escena y el sendero para tomar la altitud del GPX
MAX_TRACK_DISTANCE_M = 500
# Tolerancia para considerar un panorama equirectangular 2:1
PANORAMA_RATIO_TOLERANCE = 0.03

_EARTH_RADIUS_M = 6371000.0


def _iter_lines(geojson):
    """Devuelve las listas de coordenadas [lon, lat, (alt)] de cualquier GeoJSON de sendero."""
    if not isinstance(geojson, dict):
        return
    kind = geojson.get('type')
    if kind == 'FeatureCollection':
        for feature in geojson.get('features') or []:
            yield from _iter_lines(feature)
    elif kind == 'Feature':
        yield from _iter_lines(geojson.get('geometry'))
    elif kind == 'LineString':
        yield geojson.get('coordinates') or []
    elif kind == 'MultiLineString':
        for line in geojson.get('coordinates') or []:
            yield line


def track_lines_with_altitude(route):
    """Líneas del sendero con altitud: [[(lon, lat, alt), ...], ...]."""
    lines = []
    for raw in _iter_lines(route.geojson_track):
        pts = []
        for c in raw:
            if isinstance(c, (list, tuple)) and len(c) >= 3 and c[2] is not None:
                try:
                    pts.append((float(c[0]), float(c[1]), float(c[2])))
                except (TypeError, ValueError):
                    continue
        if pts:
            lines.append(pts)
    return lines


def _project(lat0, lon, lat):
    """Proyección equirectangular local en metros (precisa a escala de un sendero)."""
    x = math.radians(lon) * _EARTH_RADIUS_M * math.cos(math.radians(lat0))
    y = math.radians(lat) * _EARTH_RADIUS_M
    return x, y


def nearest_track_point(lines, lat, lng):
    """
    Punto del sendero más cercano a (lat, lng), interpolando la altitud sobre el segmento.
    Devuelve (distancia_m, altitud_m) o None si no hay sendero con altitud.
    """
    best = None
    px, py = _project(lat, lng, lat)
    for pts in lines:
        if len(pts) == 1:
            ax, ay = _project(lat, pts[0][0], pts[0][1])
            d = math.hypot(px - ax, py - ay)
            if best is None or d < best[0]:
                best = (d, pts[0][2])
            continue
        for (lon1, lat1, alt1), (lon2, lat2, alt2) in zip(pts, pts[1:]):
            ax, ay = _project(lat, lon1, lat1)
            bx, by = _project(lat, lon2, lat2)
            dx, dy = bx - ax, by - ay
            seg_len2 = dx * dx + dy * dy
            t = 0.0 if seg_len2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / seg_len2))
            cx, cy = ax + t * dx, ay + t * dy
            d = math.hypot(px - cx, py - cy)
            if best is None or d < best[0]:
                best = (d, alt1 + t * (alt2 - alt1))
    return best


def altitude_from_track(route, lat, lng, lines=None, max_distance_m=MAX_TRACK_DISTANCE_M):
    """Altitud (m s.n.m., entera) del sendero junto a la coordenada, o None si está lejos o no hay datos."""
    if lat is None or lng is None:
        return None
    lines = track_lines_with_altitude(route) if lines is None else lines
    if not lines:
        return None
    hit = nearest_track_point(lines, float(lat), float(lng))
    if hit is None or hit[0] > max_distance_m:
        return None
    return int(round(hit[1]))


def fill_missing_altitudes(route):
    """Completa la altitud de las escenas activas que no la tienen. Devuelve cuántas se actualizaron."""
    lines = track_lines_with_altitude(route)
    if not lines:
        return 0
    from django.utils import timezone
    from apps.tourism.models import Route, TourScene

    now = timezone.now()
    updated = 0
    for scene in route.scenes.filter(is_active=True, altitude_masl__isnull=True):
        alt = altitude_from_track(route, scene.latitude, scene.longitude, lines=lines)
        if alt is not None:
            # update() evita re-procesar la imagen panorámica en save()
            TourScene.objects.filter(pk=scene.pk).update(altitude_masl=alt, updated_at=now)
            updated += 1
    if updated:
        # Invalida el paquete offline (update() no dispara las señales)
        Route.objects.filter(pk=route.pk).update(updated_at=now)
    return updated


def _panorama_ratio(scene):
    try:
        w, h = scene.panorama_image.width, scene.panorama_image.height
    except Exception:
        return None
    if not w or not h:
        return None
    return w / h


def _panorama_exists(scene):
    if not scene.panorama_image or not scene.panorama_image.name:
        return False
    try:
        return scene.panorama_image.storage.exists(scene.panorama_image.name)
    except Exception:
        return False


def route_health(route):
    """
    Diagnóstico de la ruta para el Studio: lo que impediría o empeoraría el tour en la app móvil.
    Cada problema: {level: error|warning, code, message, scene_uuid, scene_title}.
    """
    scenes = list(route.scenes.filter(is_active=True).order_by('sequence').prefetch_related('hotspots'))
    active_ids = {s.id for s in scenes}
    lines = track_lines_with_altitude(route)
    issues = []

    def add(level, code, message, scene=None):
        issues.append({
            'level': level,
            'code': code,
            'message': message,
            'scene_uuid': str(scene.uuid) if scene else None,
            'scene_title': f'{scene.sequence}. {scene.title}' if scene else None,
        })

    if not scenes:
        add('error', 'no_scenes', 'La ruta no tiene escenas 360° activas: no aparecerá en el tour de la app.')

    fillable_altitudes = 0
    graph = {s.id: set() for s in scenes}

    for scene in scenes:
        if not _panorama_exists(scene):
            add('error', 'missing_panorama', 'Falta la imagen panorámica 360° (archivo no encontrado).', scene)
        else:
            ratio = _panorama_ratio(scene)
            if ratio is not None and abs(ratio - 2.0) > 2.0 * PANORAMA_RATIO_TOLERANCE:
                add('warning', 'panorama_ratio',
                    f'El panorama no es equirectangular 2:1 (proporción {ratio:.2f}:1); se verá deformado.', scene)

        if scene.latitude is None or scene.longitude is None:
            add('warning', 'missing_gps', 'Sin coordenadas GPS: no se mostrará en el mapa.', scene)
        elif lines:
            hit = nearest_track_point(lines, float(scene.latitude), float(scene.longitude))
            if hit and hit[0] > MAX_TRACK_DISTANCE_M:
                add('warning', 'far_from_track', f'Está a {hit[0] / 1000:.1f} km del sendero GPX; revisa sus coordenadas.', scene)

        if scene.altitude_masl is None:
            fillable = altitude_from_track(route, scene.latitude, scene.longitude, lines=lines) is not None
            fillable_altitudes += int(fillable)
            hint = ' Se puede completar desde el GPX.' if fillable else ''
            add('warning', 'missing_altitude', 'Sin altitud (m s.n.m.).' + hint, scene)

        for h in scene.hotspots.all():
            if h.type == 'navigation':
                if h.target_scene_id is None:
                    add('error', 'nav_without_target', f'El enlace «{h.title}» no tiene escena de destino.', scene)
                elif h.target_scene_id == scene.id:
                    add('error', 'nav_to_self', f'El enlace «{h.title}» apunta a la misma escena.', scene)
                elif h.target_scene_id not in active_ids:
                    add('error', 'nav_to_inactive', f'El enlace «{h.title}» apunta a una escena inactiva o de otra ruta.', scene)
                else:
                    graph[scene.id].add(h.target_scene_id)
            elif h.type == 'photo_poi' and not h.media_image:
                add('warning', 'photo_without_image', f'El punto de foto «{h.title}» no tiene fotografía.', scene)
            elif h.type == 'audio_guide' and not h.audio_url:
                add('warning', 'audio_without_url', f'La audioguía «{h.title}» no tiene audio.', scene)

    if len(scenes) > 1:
        start = scenes[0].id
        reached, queue = {start}, deque([start])
        while queue:
            for nxt in graph[queue.popleft()]:
                if nxt not in reached:
                    reached.add(nxt)
                    queue.append(nxt)
        for scene in scenes:
            if scene.id not in reached:
                add('warning', 'unreachable', 'No se puede llegar a esta escena navegando desde la primera.', scene)
            if not graph[scene.id]:
                add('warning', 'dead_end', 'Sin enlaces de navegación de salida: el visitante queda atrapado.', scene)

    errors = sum(1 for i in issues if i['level'] == 'error')
    warnings = sum(1 for i in issues if i['level'] == 'warning')
    issues.sort(key=lambda i: i['level'] != 'error')  # estable: conserva el orden de las escenas
    return {
        'status': 'error' if errors else ('warning' if warnings else 'ok'),
        'errors': errors,
        'warnings': warnings,
        'scenes': len(scenes),
        'fillable_altitudes': fillable_altitudes,
        'issues': issues,
    }


# ---------------------------------------------------------------------------
# Orientación de enlaces de navegación por rumbo GPS
# ---------------------------------------------------------------------------

def bearing_deg(lat1, lng1, lat2, lng2):
    """Rumbo geográfico (0° = norte, sentido horario) de 1 → 2."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dl = math.radians(lng2 - lng1)
    x = math.sin(dl) * math.cos(p2)
    y = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)
    return (math.degrees(math.atan2(x, y)) + 360.0) % 360.0


def distance_m(lat1, lng1, lat2, lng2):
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * _EARTH_RADIUS_M * math.asin(min(1.0, math.sqrt(a)))


def normalize_yaw(deg):
    """Ángulo en el rango [-180, 180) que usa el visor 360."""
    return ((deg + 180.0) % 360.0) - 180.0


def _has_gps(scene):
    return scene.latitude is not None and scene.longitude is not None


def navigation_angles(source, target):
    """
    Ángulos de un enlace source → target calculados con GPS y orientación (heading) de cada escena:
    yaw/pitch de la flecha en el panorama de origen y target_yaw/target_pitch de llegada.
    Devuelve None si alguna escena no tiene GPS.
    """
    if not (_has_gps(source) and _has_gps(target)):
        return None
    lat1, lng1 = float(source.latitude), float(source.longitude)
    lat2, lng2 = float(target.latitude), float(target.longitude)
    bearing = bearing_deg(lat1, lng1, lat2, lng2)
    pitch = -8.0  # flecha ligeramente bajo el horizonte, sobre el sendero
    if source.altitude_masl is not None and target.altitude_masl is not None:
        dist = max(distance_m(lat1, lng1, lat2, lng2), 1.0)
        slope = math.degrees(math.atan2(target.altitude_masl - source.altitude_masl, dist))
        pitch = max(-25.0, min(15.0, slope - 8.0))
    return {
        'yaw': round(normalize_yaw(bearing - (source.heading or 0.0)), 2),
        'pitch': round(pitch, 2),
        # Al llegar, seguir mirando en la misma dirección de marcha
        'target_yaw': round(normalize_yaw(bearing - (target.heading or 0.0)), 2),
        'target_pitch': 0.0,
    }


def orient_navigation_hotspots(route, scene_uuid=None):
    """
    Recalcula los ángulos de las flechas de navegación con GPS. Si se indica scene_uuid,
    solo las que salen de esa escena o llegan a ella. Devuelve cuántas se actualizaron.
    """
    from apps.tourism.models import Hotspot

    qs = Hotspot.objects.filter(
        type=Hotspot.HotspotType.NAVIGATION,
        source_scene__route=route,
        target_scene__isnull=False,
    ).select_related('source_scene', 'target_scene')
    if scene_uuid:
        from django.db.models import Q
        qs = qs.filter(Q(source_scene__uuid=scene_uuid) | Q(target_scene__uuid=scene_uuid))

    updated = 0
    for h in qs:
        angles = navigation_angles(h.source_scene, h.target_scene)
        if angles is None:
            continue
        for field, value in angles.items():
            setattr(h, field, value)
        h.save(update_fields=list(angles.keys()) + ['updated_at'])
        updated += 1
    return updated


def link_consecutive_scenes(route):
    """
    Crea (o reorienta) enlaces de ida y vuelta entre escenas consecutivas.
    Con GPS, las flechas apuntan hacia la escena real; sin GPS, se conservan los
    ángulos existentes o se usan 0°/180° para enlaces nuevos.
    """
    from apps.tourism.models import Hotspot

    scenes = list(route.scenes.filter(is_active=True).order_by('sequence'))
    created = 0
    for curr, nxt in zip(scenes, scenes[1:]):
        for source, target, verb, icon, fallback_yaw in (
            (curr, nxt, 'Avanzar', 'arrow_forward', 0.0),
            (nxt, curr, 'Regresar', 'arrow_back', 180.0),
        ):
            angles = navigation_angles(source, target)
            hotspot = Hotspot.objects.filter(
                source_scene=source, target_scene=target, type=Hotspot.HotspotType.NAVIGATION,
            ).first()
            if hotspot is None:
                hotspot = Hotspot(
                    source_scene=source, target_scene=target, type=Hotspot.HotspotType.NAVIGATION,
                    title=f'{verb} hacia {target.title}'[:150],
                    content=f'{verb} por el sendero hacia {target.title}',
                    yaw=fallback_yaw, pitch=-8.0, icon=icon,
                )
                created += 1
            if angles:
                for field, value in angles.items():
                    setattr(hotspot, field, value)
            hotspot.save()
    return created


# ---------------------------------------------------------------------------
# Orden de las escenas a lo largo del sendero
# ---------------------------------------------------------------------------

def along_track_position(lines, lat, lng):
    """Distancia (m) desde el inicio del sendero hasta el punto más cercano a (lat, lng)."""
    best = None
    offset = 0.0
    px, py = _project(lat, lng, lat)
    for pts in lines:
        for (lon1, lat1, _a1), (lon2, lat2, _a2) in zip(pts, pts[1:]):
            ax, ay = _project(lat, lon1, lat1)
            bx, by = _project(lat, lon2, lat2)
            dx, dy = bx - ax, by - ay
            seg_len = math.hypot(dx, dy)
            t = 0.0 if seg_len == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (seg_len ** 2)))
            d = math.hypot(px - (ax + t * dx), py - (ay + t * dy))
            if best is None or d < best[0]:
                best = (d, offset + t * seg_len)
            offset += seg_len
    return best[1] if best else None


def _track_lines_any(route):
    """Líneas del sendero aunque no tengan altitud (para ordenar por recorrido)."""
    lines = []
    for raw in _iter_lines(route.geojson_track):
        pts = []
        for c in raw:
            if isinstance(c, (list, tuple)) and len(c) >= 2:
                try:
                    pts.append((float(c[0]), float(c[1]), float(c[2]) if len(c) > 2 and c[2] is not None else 0.0))
                except (TypeError, ValueError):
                    continue
        if len(pts) >= 2:
            lines.append(pts)
    return lines


def apply_scene_order(route, ordered_uuids):
    """Asigna secuencias 1..n según la lista de UUIDs; las escenas no listadas van al final."""
    from apps.tourism.models import TourScene

    scenes = {str(s.uuid): s for s in route.scenes.all()}
    ordered = [scenes[u] for u in ordered_uuids if u in scenes]
    rest = sorted((s for u, s in scenes.items() if u not in set(ordered_uuids)), key=lambda s: (s.sequence, s.created_at))
    for seq, scene in enumerate(ordered + rest, start=1):
        if scene.sequence != seq:
            TourScene.objects.filter(pk=scene.pk).update(sequence=seq)
    # update() no dispara señales: invalidar a mano el paquete offline
    from django.utils import timezone
    from apps.tourism.models import Route
    Route.objects.filter(pk=route.pk).update(updated_at=timezone.now())
    return [str(s.uuid) for s in ordered + rest]


def auto_order_scenes(route):
    """
    Ordena las escenas activas según su posición a lo largo del sendero GPX.
    Las escenas sin GPS conservan su orden relativo al final. Devuelve el orden o None si no hay sendero.
    """
    lines = _track_lines_any(route)
    if not lines:
        return None
    scenes = list(route.scenes.filter(is_active=True).order_by('sequence'))
    with_pos, without = [], []
    for s in scenes:
        pos = along_track_position(lines, float(s.latitude), float(s.longitude)) if _has_gps(s) else None
        (with_pos if pos is not None else without).append((pos, s))
    with_pos.sort(key=lambda x: x[0])
    return apply_scene_order(route, [str(s.uuid) for _, s in with_pos] + [str(s.uuid) for _, s in without])
