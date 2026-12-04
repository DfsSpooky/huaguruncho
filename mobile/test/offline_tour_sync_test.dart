import 'package:drift/drift.dart' hide isNull, isNotNull;
import 'package:drift/native.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:huaguruncho_360/core/constants/api_endpoints.dart';
import 'package:huaguruncho_360/core/database/app_database.dart';
import 'package:huaguruncho_360/core/network/dio_client.dart';
import 'package:huaguruncho_360/core/storage/secure_storage_service.dart';
import 'package:huaguruncho_360/features/tours/data/tours_repository.dart';

const _routeUuid = 'route-1';

LocalRoutesCompanion _route(int version) => LocalRoutesCompanion(
      serverUuid: const Value(_routeUuid),
      name: Value('Ruta v$version'),
      description: const Value(''),
      difficulty: const Value('moderada'),
      distanceKm: const Value(5.0),
      estimatedDurationMinutes: const Value(60),
      isDownloaded: const Value(true),
      packageVersion: Value(version),
    );

LocalScenesCompanion _scene(String uuid, String title, {double initialYaw = 0}) =>
    LocalScenesCompanion(
      serverUuid: Value(uuid),
      routeServerUuid: const Value(_routeUuid),
      title: Value(title),
      panoramaLocalPath: const Value(''),
      initialYaw: Value(initialYaw),
      initialPitch: const Value(-5.0),
      heading: const Value(90.0),
      altitudeMasl: const Value(4200),
    );

LocalHotspotsCompanion _hotspot(String uuid, String source, String? target) =>
    LocalHotspotsCompanion(
      serverUuid: Value(uuid),
      sourceSceneUuid: Value(source),
      targetSceneUuid: Value(target),
      type: const Value('navigation'),
      yaw: const Value(30.0),
      title: Value('Hotspot $uuid'),
      targetYaw: const Value(120.0),
      targetPitch: const Value(-10.0),
      audioUrl: const Value('https://example.test/a.mp3'),
      icon: const Value('hiking'),
    );

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  driftRuntimeOptions.dontWarnAboutMultipleDatabases = true;

  group('Sincronización offline de tours 360°', () {
    late AppDatabase db;

    setUp(() => db = AppDatabase.forTesting(NativeDatabase.memory()));
    tearDown(() => db.close());

    test('re-descargar una ruta actualiza sin errores de UNIQUE y elimina lo borrado', () async {
      await db.replaceRouteContent(
        route: _route(1),
        scenes: [_scene('s1', 'Plaza'), _scene('s2', 'Laguna')],
        hotspots: [_hotspot('h1', 's1', 's2'), _hotspot('h2', 's2', 's1')],
      );

      await db.replaceRouteContent(
        route: _route(2),
        scenes: [_scene('s1', 'Plaza renovada')],
        hotspots: [_hotspot('h1', 's1', null)],
      );

      final routes = await db.getAllDownloadedRoutes();
      expect(routes.single.packageVersion, 2);
      final scenes = await db.getScenesForRoute(_routeUuid);
      expect(scenes.map((s) => s.title), ['Plaza renovada']);
      expect(await db.getHotspotsForScene('s2'), isEmpty);
      expect((await db.getHotspotsForScene('s1')).single.targetSceneUuid, isNull);
    });

    test('upserts individuales por serverUuid no fallan al repetirse', () async {
      await db.insertOrUpdateScene(_scene('s1', 'A'));
      await db.insertOrUpdateScene(_scene('s1', 'B'));
      expect((await db.getSceneByUuid('s1'))!.title, 'B');

      await db.toggleChecklistItem('agua', true);
      await db.toggleChecklistItem('agua', false);
      expect((await db.getChecklist()).single.isChecked, isFalse);
    });

    test('el visor offline conserva ángulos, ángulo de llegada, audio e icono', () async {
      await db.replaceRouteContent(
        route: _route(1),
        scenes: [_scene('s1', 'Plaza', initialYaw: 75.0), _scene('s2', 'Laguna')],
        hotspots: [_hotspot('h1', 's1', 's2')],
      );

      // Backend inaccesible → fuerza el fallback offline desde Drift
      ApiEndpoints.setBaseUrl('http://127.0.0.1:9/api/v1');
      final repo = ToursRepository(
        dioClient: DioClient(storageService: SecureStorageService()),
        db: db,
      );
      final scenes = await repo.getScenesForRoute(_routeUuid);

      final plaza = scenes.firstWhere((s) => s.uuid == 's1');
      expect(plaza.initialYaw, 75.0);
      expect(plaza.initialPitch, -5.0);
      expect(plaza.heading, 90.0);
      expect(plaza.altitudeMasl, 4200);

      final h = plaza.hotspots.single;
      expect(h.isNavigation, isTrue);
      expect(h.targetYaw, 120.0);
      expect(h.targetPitch, -10.0);
      expect(h.audioUrl, 'https://example.test/a.mp3');
      expect(h.icon, 'hiking');
    });

    test('migración v2 → v3 conserva datos y añade las columnas nuevas', () async {
      final legacy = AppDatabase.forTesting(NativeDatabase.memory(setup: (raw) {
        raw.execute('''
          CREATE TABLE local_scenes (
            id INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
            server_uuid TEXT NOT NULL UNIQUE,
            route_server_uuid TEXT NOT NULL,
            title TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            panorama_local_path TEXT NOT NULL,
            thumbnail_local_path TEXT NULL,
            latitude REAL NULL,
            longitude REAL NULL,
            sequence INTEGER NOT NULL DEFAULT 1
          );''');
        raw.execute('''
          CREATE TABLE local_hotspots (
            id INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
            server_uuid TEXT NOT NULL UNIQUE,
            source_scene_uuid TEXT NOT NULL,
            target_scene_uuid TEXT NULL,
            type TEXT NOT NULL DEFAULT 'navigation',
            yaw REAL NOT NULL DEFAULT 0.0,
            pitch REAL NOT NULL DEFAULT 0.0,
            title TEXT NOT NULL,
            content TEXT NOT NULL DEFAULT ''
          );''');
        raw.execute("INSERT INTO local_scenes (server_uuid, route_server_uuid, title, panorama_local_path) "
            "VALUES ('s1', '$_routeUuid', 'Plaza', '')");
        raw.execute("INSERT INTO local_hotspots (server_uuid, source_scene_uuid, title) VALUES ('h1', 's1', 'Ir')");
        raw.execute('PRAGMA user_version = 2');
      }));
      addTearDown(legacy.close);

      final scene = await legacy.getSceneByUuid('s1');
      expect(scene!.title, 'Plaza');
      expect(scene.initialYaw, 0.0);
      expect(scene.altitudeMasl, isNull);
      final hotspot = (await legacy.getHotspotsForScene('s1')).single;
      expect(hotspot.targetYaw, isNull);
      expect(hotspot.icon, isNull);
    });
  });
}
