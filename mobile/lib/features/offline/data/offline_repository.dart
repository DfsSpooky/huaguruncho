import 'package:dio/dio.dart';
import 'package:drift/drift.dart';
import '../../../core/constants/api_endpoints.dart';
import '../../../core/database/app_database.dart';
import '../../../core/network/dio_client.dart';
import '../../../core/storage/local_file_service.dart';
import '../domain/offline_package_model.dart';

class OfflineRepository {
  final DioClient _dioClient;
  final AppDatabase _db;
  final LocalFileService _fileService;

  OfflineRepository({
    required DioClient dioClient,
    required AppDatabase db,
    required LocalFileService fileService,
  })  : _dioClient = dioClient,
        _db = db,
        _fileService = fileService;

  Future<OfflinePackageModel?> getPackageManifest(String routeUuid) async {
    try {
      final response = await _dioClient.dio.get(ApiEndpoints.routeOfflinePackage(routeUuid));
      if (response.statusCode == 200 && response.data != null) {
        return OfflinePackageModel.fromJson(response.data);
      }
    } catch (_) {}
    return null;
  }

  Future<void> downloadRoutePackage({
    required String routeUuid,
    required Function(double progress, String currentAction) onProgress,
  }) async {
    onProgress(0.1, 'Obteniendo manifiesto del paquete...');
    final pkg = await getPackageManifest(routeUuid);
    if (pkg == null) {
      throw Exception('No se pudo descargar el manifiesto del paquete offline.');
    }

    final manifest = pkg.manifest;
    final routeData = manifest['route'] as Map<String, dynamic>;
    final scenesData = manifest['scenes'] as List<dynamic>? ?? [];

    final routeCompanion = LocalRoutesCompanion(
      serverUuid: Value(routeUuid),
      name: Value(routeData['name'] as String? ?? 'Ruta Huaguruncho'),
      description: Value(routeData['description'] as String? ?? ''),
      difficulty: Value(routeData['difficulty'] as String? ?? 'moderada'),
      distanceKm: Value((routeData['distance_km'] as num?)?.toDouble() ?? 0.0),
      estimatedDurationMinutes: Value((routeData['estimated_duration_minutes'] as num?)?.toInt() ?? 0),
      isDownloaded: const Value(true),
      packageVersion: Value(pkg.version),
      downloadedAt: Value(DateTime.now()),
    );

    // 1. Descargar panoramas 360 antes de tocar la BD local, para no perder
    //    el contenido offline previo si la descarga se interrumpe.
    final totalScenes = scenesData.length;
    final sceneCompanions = <LocalScenesCompanion>[];
    final hotspotCompanions = <LocalHotspotsCompanion>[];
    int sceneIndex = 0;

    for (final raw in scenesData) {
      sceneIndex++;
      final s = raw as Map<String, dynamic>;
      final sceneUuid = s['uuid'] as String;
      final title = s['title'] as String? ?? 'Escena $sceneIndex';
      final panoUrl = s['panorama_image_url'] as String?;

      onProgress(
        0.1 + (0.8 * (sceneIndex / (totalScenes == 0 ? 1 : totalScenes))),
        'Descargando panorama 360 ($sceneIndex/$totalScenes): $title',
      );

      String localPath = '';
      if (panoUrl != null && panoUrl.isNotEmpty) {
        try {
          final imgResponse = await _dioClient.dio.get<List<int>>(
            panoUrl,
            options: Options(responseType: ResponseType.bytes),
          );
          if (imgResponse.data != null) {
            localPath = await _fileService.saveDownloadedPanorama(imgResponse.data!, sceneUuid);
          }
        } catch (_) {
          // Si falla la descarga remota de imagen individual, dejar path vacío para fallback local
        }
      }

      sceneCompanions.add(
        LocalScenesCompanion(
          serverUuid: Value(sceneUuid),
          routeServerUuid: Value(routeUuid),
          title: Value(title),
          description: Value(s['description'] as String? ?? ''),
          panoramaLocalPath: Value(localPath),
          latitude: Value(_toDouble(s['latitude'])),
          longitude: Value(_toDouble(s['longitude'])),
          altitudeMasl: Value((s['altitude_masl'] as num?)?.toInt()),
          heading: Value(_toDouble(s['heading']) ?? 0.0),
          initialYaw: Value(_toDouble(s['initial_yaw']) ?? 0.0),
          initialPitch: Value(_toDouble(s['initial_pitch']) ?? 0.0),
          sequence: Value((s['sequence'] as num?)?.toInt() ?? sceneIndex),
        ),
      );

      final hotspots = s['hotspots'] as List<dynamic>? ?? [];
      for (final rawHotspot in hotspots) {
        final h = rawHotspot as Map<String, dynamic>;
        hotspotCompanions.add(
          LocalHotspotsCompanion(
            serverUuid: Value(h['uuid'] as String),
            sourceSceneUuid: Value(sceneUuid),
            targetSceneUuid: Value(h['target_scene_uuid'] as String?),
            type: Value(h['type'] as String? ?? 'navigation'),
            yaw: Value(_toDouble(h['yaw']) ?? 0.0),
            pitch: Value(_toDouble(h['pitch']) ?? 0.0),
            title: Value(h['title'] as String? ?? ''),
            content: Value(h['content'] as String? ?? ''),
            targetYaw: Value(_toDouble(h['target_yaw'])),
            targetPitch: Value(_toDouble(h['target_pitch'])),
            mediaImageUrl: Value(_nonEmpty(h['media_image_url'])),
            audioUrl: Value(_nonEmpty(h['audio_url'])),
            icon: Value(_nonEmpty(h['icon'])),
          ),
        );
      }
    }

    // 2. Reemplazar ruta, escenas y hotspots en una sola transacción
    onProgress(0.95, 'Guardando contenido offline...');
    final previousScenes = await _db.getScenesForRoute(routeUuid);
    await _db.replaceRouteContent(
      route: routeCompanion,
      scenes: sceneCompanions,
      hotspots: hotspotCompanions,
    );

    // Borrar panoramas de escenas que ya no existen en el servidor
    final keptPaths = sceneCompanions.map((c) => c.panoramaLocalPath.value).toSet();
    await _fileService.deletePanoramaFiles(
      previousScenes.map((s) => s.panoramaLocalPath).where((p) => !keptPaths.contains(p)),
    );

    onProgress(1.0, '¡Descarga completada!');
  }

  Future<void> removeDownloadedRoute(String routeUuid) async {
    final scenes = await _db.getScenesForRoute(routeUuid);
    await _db.deleteRouteAndContent(routeUuid);
    // Solo los panoramas de esta ruta: las demás rutas descargadas siguen offline
    await _fileService.deletePanoramaFiles(scenes.map((s) => s.panoramaLocalPath));
  }

  Future<List<LocalRoute>> getDownloadedRoutes() => _db.getAllDownloadedRoutes();

  static double? _toDouble(dynamic v) {
    if (v is num) return v.toDouble();
    if (v is String) return double.tryParse(v);
    return null;
  }

  static String? _nonEmpty(dynamic v) {
    final str = v?.toString().trim();
    return (str == null || str.isEmpty) ? null : str;
  }
}
