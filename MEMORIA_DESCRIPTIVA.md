# MEMORIA DESCRIPTIVA DEL PROYECTO

## HUAGURUNCHO 360° — Plataforma Integral de Turismo Sostenible, Recorridos Virtuales 360° y Control Ambiental "Huella Cero"

---

## 1. Ficha Técnica

| Atributo | Detalle |
| :--- | :--- |
| **Nombre del proyecto** | HUAGURUNCHO 360° |
| **Lema** | *"Explora, cuida y recorre el Nevado Huaguruncho"* |
| **Área de influencia** | Distrito de Huachón, provincia y departamento de Pasco, Perú — Cordillera del Nevado Huaguruncho (5,742 m s.n.m.) |
| **Versión** | 2.0.0 (App Flutter `1.0.0+1`, Workspace Rust `2.0.0`, API REST `1.0.0`) |
| **Tipo de solución** | Monorepo multiplataforma: Aplicación móvil offline-first, API REST, CMS/Landing Web, Studio 360° y motor nativo de alto rendimiento |
| **Dominio de producción** | `apih.aquienpasco.com` (API y administración) / `huaguruncho.aquienpasco.com` (portal público) |
| **Lenguajes principales** | Dart (Flutter), Python (Django / DRF), Rust, JavaScript, HTML5, CSS3 |
| **Bases de datos** | PostgreSQL 16 (producción), SQLite (desarrollo local backend y persistencia móvil vía Drift) |
| **Documentación de API** | OpenAPI 3.0 (`/api/schema/`), Swagger UI (`/api/docs/`), ReDoc (`/api/redoc/`) |
| **Fecha de documentación** | Diciembre 2026 |

---

## 2. Resumen Ejecutivo

**HUAGURUNCHO 360°** es una plataforma digital diseñada para promover el turismo de alta montaña responsable, fortalecer la seguridad de los visitantes y apoyar la conservación ambiental del Nevado Huaguruncho (Huachón, Pasco, Perú).

La solución articula cuatro componentes principales dentro de un único monorepo:

1. **Aplicación móvil Android/Flutter con enfoque Offline-First**, capaz de operar sin cobertura celular mediante SQLite local (Drift), paquetes de rutas descargables, visor panorámico 360° embebido (WebView WebGL autónomo), seguimiento GPS en vivo, telemetría meteorológica, audioguías culturales, directorio comunitario, botón SOS, eco-reportes y un módulo exclusivo para guardaparques.
2. **Backend API REST y Panel Administrativo (Django 5 + Django REST Framework)**, que centraliza el catálogo turístico, la autenticación (JWT y Google Sign-In), la sincronización por lotes idempotente, el consumo calibrado de clima (Open-Meteo), la generación de paquetes offline ZIP y el **Studio 360°** interactivo para editar escenas, hotspots, rutas GPX y altitudes.
3. **Portal Web Público y CMS Dinámico (Django Templates + HTMX)**, administrable desde Django Admin para gestionar héroe principal, video promocional (YouTube o archivo MP4/WebM/MOV), métricas, beneficios, hitos altimétricos, experiencias locales, preguntas frecuentes, audioguías y descarga directa del archivo APK.
4. **Motor Nativo en Rust (`huaguruncho_core` + `huaguruncho_server`)**, compilado como librería dinámica/estática con interfaz C ABI (FFI hacia Python vía `ctypes` y hacia Flutter/Dart vía `dart:ffi`) y también expuesto como microservicio HTTP (Axum + Tokio) para procesamiento GPX, simplificación de tracks Ramer-Douglas-Peucker, evaluación de telemetría GPS, empaquetado ZIP con hashes SHA-256/BLAKE3, extracción de metadatos EXIF y auditoría criptográfica de residuos "Huella Cero".

---

## 3. Problemática, Justificación y Objetivos

### 3.1 Problemáticas identificadas

| Problemática en campo | Respuesta implementada en la plataforma |
| :--- | :--- |
| **Ausencia o intermitencia de red celular en alta montaña** | Arquitectura Offline-First en Flutter con Drift (SQLite), descarga previa de paquetes de ruta (manifiesto JSON + panoramas 360° + GeoJSON) y colas de sincronización idempotente (`local_uuid`). |
| **Contaminación por residuos sólidos en senderos y lagunas glaciares** | Puesto de Control "Huella Cero" exclusivo para guardaparques, que registra el inventario de residuos al ascenso e inspecciona su retorno al descenso, generando un sello de verificación criptográfico. |
| **Riesgos de seguridad, extravío y mal de altura (soroche)** | Seguimiento GPS en vivo con detección de desvío de sendero, listas de verificación de equipamiento y salud persistentes, asesor interactivo de altitud en el portal web, alertas climáticas y acceso rápido a contactos de emergencia SOS. |
| **Desconocimiento previo del nivel técnico de las rutas** | Visor virtual 360° interactivo (móvil y web) con hotspots de navegación, advertencias, fotografías de interés y audioguías, además de perfiles altimétricos y métricas extraídas de archivos GPX. |
| **Baja visibilidad digital de emprendedores y cultura local** | Directorio comunitario de guías, arrieros, hospedajes, gastronomía y artesanía con reseñas, catálogo de biodiversidad con nombres en quechua y audioguías bilingües (español y quechua). |

### 3.2 Objetivo general

Desarrollar e integrar una plataforma tecnológica multiplataforma que permita la exploración virtual y presencial del Nevado Huaguruncho de manera segura, sostenible y resiliente ante la falta de conectividad, facilitando simultáneamente la gestión operativa de guardaparques, personal municipal y administradores turísticos.

### 3.3 Objetivos específicos

- Proveer una experiencia móvil offline-first para consulta de rutas, mapas GPX, tours virtuales 360°, audioguías, seguridad y captura de eco-reportes.
- Implementar un módulo de control de visitantes y retorno de residuos ("Huella Cero") restringido a roles autorizados.
- Garantizar la integridad y no duplicación de datos al sincronizar información desde zonas sin señal mediante identificadores UUIDv4 locales y lotes idempotentes.
- Ofrecer herramientas web para la edición visual de recorridos 360° (Studio 360°) y la administración completa de contenidos del portal público (Landing CMS).
- Acelerar operaciones geoespaciales, de empaquetado y de auditoría criptográfica mediante un motor nativo en Rust con respaldo automático (*fallback*) en Python y Dart.

---

## 4. Alcance y Perfiles de Usuario (RBAC)

El modelo de usuario personalizado (`apps.accounts.models.User`) utiliza el correo electrónico como identificador principal e implementa control de acceso basado en roles:

| Rol (`User.Role`) | Descripción y alcance principal |
| :--- | :--- |
| **`turista`** | Rol asignado por defecto al registrarse o iniciar sesión con Google. Explora rutas, tours 360°, clima, biodiversidad, audioguías, servicios comunitarios, pasaporte digital, checklist de seguridad y eco-reportes. |
| **`guia`** | Guía autorizado de montaña con acceso a información técnica de rutas y capacidades operativas definidas por los permisos del backend. |
| **`guardaparque`** | Guardaparque / Guardabosques con acceso al módulo exclusivo del Puesto de Control "Huella Cero" (registro de ingreso, monitoreo de visitantes en montaña, inspección de retorno de residuos y sincronización offline). |
| **`municipalidad`** | Personal municipal / guardaparque con acceso a supervisión de visitantes, reportes ambientales y gestión administrativa. |
| **`administrador`** | Acceso completo al panel Django Admin, Studio 360°, CMS de la landing page, moderación de contenidos y gestión de usuarios/roles. |

La aplicación móvil aplica **autenticación progresiva**: el turista puede explorar rutas, visor 360°, seguridad y crear reportes locales sin iniciar sesión; la autenticación mediante Google Sign-In o JWT se exige cuando corresponde sincronizar o acceder a funciones protegidas por rol (como el Puesto de Control o la gestión de cuenta).

---

## 5. Arquitectura General del Sistema

```mermaid
flowchart LR
    subgraph Cliente["Capa Cliente"]
        M["App Móvil Flutter\n(Riverpod + GoRouter + Drift SQLite\n+ WebView 360° WebGL + flutter_map)"]
        W["Navegador Web\n(Landing CMS + HTMX + Studio 360°\n+ Django Admin)"]
    end

    subgraph Proxy["Capa de Entrada / Despliegue"]
        N["Nginx / Coolify\n(HTTPS, Estáticos, Media, Reverse Proxy)"]
    end

    subgraph Backend["Capa de Servicios"]
        D["Backend Django 5 + DRF\n(Gunicorn, SimpleJWT, Google Auth,\nOpenAPI/Swagger, 6 Apps)"]
        R["Microservicio Rust\nhuaguruncho_server (Axum + Tokio)\nPuerto 8081"]
        FFI["Motor Nativo Rust\nhuaguruncho_core\n(C ABI / FFI: ctypes y dart:ffi)"]
    end

    subgraph Datos["Capa de Persistencia y Terceros"]
        PG[("PostgreSQL 16 (Prod)\nSQLite (Dev)")]
        FS[("Volumen Media\nPanoramas, Miniaturas,\nZIP Offline, Video, APK")]
        OM["Open-Meteo API\n(Telemetría Yanacancha)"]
        GO["Google OAuth 2.0\n(ID Token Verification)"]
    end

    M -- "REST JSON / Multipart + JWT" --> N
    W -- "HTTP / HTMX / Admin" --> N
    N --> D
    D --> PG
    D --> FS
    D -- "FFI (ctypes)" --> FFI
    M -- "FFI (dart:ffi)" --> FFI
    D -. "HTTP interno" .-> R
    R --> FFI
    R --> FS
    D -- "HTTPS (caché 15 min)" --> OM
    D -- "Verificación token" --> GO
```

### Principios arquitectónicos aplicados

1. **Monorepo modular**: Separación clara en `backend/`, `mobile/`, `rust/` y `deploy/`.
2. **Feature-First + Clean Architecture pragmática en Flutter**: `lib/core/` contiene servicios transversales (red, base de datos, tema, almacenamiento seguro, FFI, sincronización) y `lib/features/<modulo>/` separa `data/`, `domain/` y `presentation/`.
3. **Offline-First**: La app móvil lee y persiste información crítica en SQLite local (Drift) y sincroniza hacia la API al recuperar conectividad.
4. **Degradación elegante (*Graceful Fallback*)**: Tanto Python (`rust_bridge.py`) como Flutter (`rust_core_service.dart`) detectan en tiempo de ejecución la presencia de `libhuaguruncho_core`; si el binario nativo no está disponible en el entorno, el sistema opera sin interrupciones mediante implementaciones de respaldo.
5. **Integridad e idempotencia**: Cada eco-reporte y cada registro de puesto de control se identifica con un `local_uuid` único generado en el dispositivo, impidiendo duplicados durante reintentos o sincronizaciones parciales.

---

## 6. Stack Tecnológico

### 6.1 Backend Web y API (`backend/`)

| Tecnología | Versión / Requisito | Propósito |
| :--- | :--- | :--- |
| Python | 3.12 | Lenguaje del servidor y scripts de gestión |
| Django | `>=5.1,<5.2` | Framework web, ORM, migraciones, admin y plantillas |
| Django REST Framework | `>=3.15.2` | API REST, serializers, ViewSets, paginación y throttling |
| djangorestframework-simplejwt | `>=5.3.1` | Autenticación JWT con refresh rotativo |
| google-auth | `>=2.35.0` | Verificación de ID Tokens de Google Sign-In |
| django-cors-headers | `>=4.4.0` | Política CORS configurable por entorno |
| drf-spectacular | `>=0.27.2` | Esquema OpenAPI 3.0, Swagger UI y ReDoc |
| django-filter | `>=24.3` | Filtrado declarativo en endpoints |
| Pillow | `>=10.4.0` | Optimización de panoramas 360°, portadas y miniaturas |
| gpxpy | `>=1.6.2` | Parsing GPX de respaldo en Python |
| reportlab | `>=4.2.0` | Generación de fichas técnicas / exportación PDF de rutas |
| python-decouple | `>=3.8` | Gestión de variables de entorno |
| requests | `>=2.32.0` | Integraciones HTTP salientes |
| HTMX / CSS / JS | Integrados en plantillas | Interactividad dinámica en Landing Page y Studio 360° |

### 6.2 Aplicación Móvil (`mobile/`)

| Tecnología / Paquete | Versión | Propósito |
| :--- | :--- | :--- |
| Flutter / Dart SDK | Dart `>=3.0.0 <4.0.0` (probado con 3.13.1) | Interfaz multiplataforma Android-first |
| `flutter_riverpod` | `^2.5.1` | Gestión reactiva de estado |
| `go_router` | `^14.2.7` | Navegación declarativa con `StatefulShellRoute` (4 pestañas) y rutas de detalle |
| `dio` | `^5.7.0` | Cliente HTTP REST y descargas con progreso |
| `drift` + `sqlite3_flutter_libs` | `^2.20.0` / `^0.5.24` | Base de datos local tipada SQLite (esquema v3) |
| `flutter_secure_storage` | `^9.2.2` | Almacenamiento seguro de tokens y sesión |
| `google_sign_in` | `^7.2.0` | Autenticación con cuenta Google |
| `webview_flutter` | `^4.9.0` | Contenedor del visor panorámico 360° WebGL local |
| `flutter_map` + `latlong2` | `^8.3.2` / `^0.10.1` | Mapas interactivos y trazados GPX/GeoJSON |
| `geolocator` | `^12.0.0` | Geolocalización satelital GPS |
| `image_picker` | `^1.1.2` | Captura y selección de evidencias fotográficas |
| `connectivity_plus` | `^6.0.5` | Detección reactiva de conectividad |
| `audioplayers` | `^6.8.1` | Reproducción de audioguías culturales |
| `archive` | `^3.6.1` | Descompresión de paquetes offline ZIP |
| `ffi` + `ffigen` | `^2.2.0` / `^23.0.0` | Bindings nativos hacia `libhuaguruncho_core` |
| `uuid`, `intl`, `url_launcher`, `path`, `path_provider` | Varias | Identificadores UUIDv4, formato regional, enlaces externos y rutas locales |

### 6.3 Motor Nativo Rust (`rust/`)

| Crate | Versión | Propósito |
| :--- | :--- | :--- |
| `huaguruncho_core` | `2.0.0` (`rlib`, `cdylib`, `staticlib`) | Librería nativa compartida y bindings C ABI |
| `huaguruncho_server` | `2.0.0` | Microservicio HTTP en puerto `8081` |
| `axum` + `tokio` + `tower-http` | `0.7` / `1.40` / `0.6` | Servidor HTTP asíncrono y CORS |
| `quick-xml` | `0.36` | Parser XML en streaming de archivos GPX |
| `zip` | `2.2` | Generación de paquetes offline comprimidos (DEFLATE) |
| `sha2`, `blake3`, `hmac`, `hex` | `0.10` / `1.5` / `0.12` / `0.4` | Integridad de paquetes y sellos criptográficos |
| `image`, `kamadak-exif`, `rayon` | `0.25` / `0.5` / `1.10` | Procesamiento de imágenes, extracción EXIF y paralelismo |

### 6.4 Infraestructura y Despliegue

- **Docker Compose** (`docker-compose.yml` para desarrollo, `deploy/docker-compose.prod.yml` y `docker-compose.coolify.yml` para producción).
- **PostgreSQL 16 Alpine** con healthchecks y volumen persistente `postgres_data`.
- **Volumen compartido `media_data`** entre `backend` y `rust_engine` para procesar y servir panoramas, evidencias, APK, videos y paquetes ZIP offline.
- **Nginx** con configuración de reverse proxy (`deploy/nginx/apih.aquienpasco.com.conf` y `deploy/nginx/nginx-docker.conf`).

---

## 7. Descripción Funcional por Módulos

### 7.1 Backend Django (6 aplicaciones modulares)

1. **`apps.common`**: Modelos base abstractos (`UUIDModel`, `TimeStampedModel`), paginación estándar (`StandardResultsSetPagination`), excepciones y permisos reutilizables, `context_processors.py` para estadísticas del dashboard admin, optimizador inteligente de imágenes (`image_optimizer.py`), puente FFI hacia Rust (`rust_bridge.py`), endpoints de salud (`/health/`, `/api/v1/health/`) y servicio seguro de archivos media.
2. **`apps.accounts`**: Modelo `User` personalizado con autenticación por correo electrónico y roles (`turista`, `guia`, `administrador`, `municipalidad`, `guardaparque`). Endpoints para registro, inicio de sesión clásico JWT, inicio de sesión/registro con Google Sign-In (`GoogleLoginView`), refresco de tokens, consulta/actualización de perfil y eliminación permanente de cuenta (`DeleteAccountView`).
3. **`apps.tourism`**: Núcleo turístico y operativo. Gestiona rutas con auto-procesamiento de archivos GPX (distancia, desnivel positivo/negativo, cotas, GeoJSON y perfil altimétrico), escenas 360° (auto-extracción EXIF de GPS/rumbo, altitud desde track GPX, optimización WebGL máx. 4096 px 2:1 y miniaturas 640×320), hotspots interactivos (navegación, información, foto POI, audioguía y advertencia, con miniaturas cuadradas de 256 px para tooltips móviles), puntos de interés, recomendaciones de seguridad, biodiversidad, estaciones y alertas meteorológicas, audioguías bilingües, servicios comunitarios con reseñas, contactos SOS, publicaciones comunitarias, medallas y sellos del pasaporte, avisos municipales, bitácora de expediciones y registros del Puesto de Control "Huella Cero". Incluye además:
   - **Studio 360°** (`backend/templates/admin/tourism/route/studio.html`, `studio-plus.js`, `studio-plus.css`, `services/route_studio.py`): editor visual interactivo integrado al admin para administrar nodos/escenas, arrastrar y vincular hotspots, validar salud del recorrido, auto-enlazar secuencias, rellenar altitudes desde el GPX, importar tracks GPX y exportar PDF.
   - **Servicio meteorológico** (`services/weather_service.py` y comando `sync_weather`): integra la API gratuita Open-Meteo para Yanacancha (Cerro de Pasco, 4,380 m s.n.m.) con caché de 15 minutos y aplica perfiles altitudinales calibrados (desde Huachón 3,400 m hasta Cumbre Huaguruncho 5,742 m, con offset de −5.5 °C en el nevado según criterio técnico local), generando alertas automáticas ante temperaturas bajo cero.
   - **Comandos de gestión**: `seed_huaguruncho`, `sync_weather`, `optimize_hotspot_media`.
4. **`apps.environmental_reports`**: Gestión de eco-reportes ciudadanos (`basura`, `incendio`, `accidente`, `senalizacion_danada`, `flora_fauna_afectada`, `otro`) con ciclo de estado (`pendiente`, `recibido`, `en_revision`, `atendido`, `cerrado`), evidencias fotográficas optimizadas (máx. 1920 px), sincronización por lotes idempotente (`sync-batch/` mediante `local_uuid`), consulta de reportes propios (`/me/`) y endpoints administrativos de revisión.
5. **`apps.offline_packages`**: Construcción y publicación de manifiestos JSON por ruta (`OfflinePackage`) y generación de archivos ZIP descargables cacheados en disco (`package_<uuid>.zip` + `package_<uuid>.sha256`), incluyendo `manifest.json`, `track.geojson`, `README_OFFLINE.txt` y panoramas 360°. Utiliza el empaquetador nativo en Rust cuando está disponible y dispone de respaldo con `zipfile` de Python.
6. **`apps.landing`**: Portal web público e interactivo administrable desde Django Admin mediante modelos CMS: `LandingHeroConfig` (incluyendo video configurable de YouTube con `youtube-nocookie.com` o archivo MP4/WebM/MOV con poster y modo de visualización, más carga de APK, versión, tamaño y QR), `LandingMetric`, `LandingFeature`, `LandingWaypoint`, `LandingExperience`, `LandingFAQ` y `LandingAudioGuide`. Provee además `robots.txt`, `sitemap.xml` y 6 endpoints HTMX (`/htmx/routes/`, `/htmx/safety-check/`, `/htmx/weather-telemetry/`, `/htmx/tour-scene/`, `/htmx/subscribe/`, `/htmx/guardian-stamp/`).

### 7.2 Aplicación Móvil Flutter (12 módulos + navegación)

La navegación principal usa `GoRouter` con un `StatefulShellRoute.indexedStack` de 4 ramas (Inicio, Rutas, Tour 360°, Mis Reportes) más pantallas de detalle en el navegador raíz:

| Módulo (`mobile/lib/features/`) | Funcionalidades clave |
| :--- | :--- |
| **`auth`** | Inicio de sesión con Google Sign-In, gestión de sesión segura con JWT, refresco silencioso de perfil/rol y cierre rápido de sesión. |
| **`home`** | Pantalla de inicio (`HomeScreen`), splash, onboarding, uso responsable, dashboard de expedición, avisos municipales, servicios comunitarios, eco-pasaporte y perfil (con opción de eliminar cuenta). |
| **`routes`** | Listado de rutas, detalle con métricas/altimetría y mapa interactivo (`flutter_map`). |
| **`tours`** | Visor virtual 360° embebido (`webview_flutter` + `assets/web/viewer_360.{html,css,js}`) con rotación táctil, zoom, hotspots con tooltips optimizados y visor de detalle de foto; Live Trekking GPS; audioguías culturales. |
| **`offline`** | Gestor y descarga de paquetes offline con barra de progreso, verificación e importación a Drift SQLite. |
| **`reports`** | Creación de eco-reportes con GPS y foto (cámara/galería), listado de reportes propios, detalle y cola de sincronización idempotente. |
| **`checkpoint`** | **Módulo exclusivo de Guardaparques ("Huella Cero")**: dashboard de visitantes activos en montaña, registro de ingreso con declaración de residuos (botellas, latas, envoltorios, bolsas, pilas, envases de gas), inspección de salida/descenso y sincronización batch offline. |
| **`safety`** | Recomendaciones de seguridad, checklist interactivo persistente, checklist de trekking, registro de expedición y pantalla SOS de emergencia. |
| **`weather`** | Monitoreo de estaciones meteorológicas por altitud, alertas y efectos visuales animados de clima. |
| **`biodiversity`** | Catálogo de flora, fauna, aves y especies endémicas con estado de conservación UICN/SERFOR y rol ecológico. |
| **`community`** | Muro comunitario de centinelas ambientales (fotografías, avistamientos, consejos, acciones ecológicas). |
| **`gamification`** | Pasaporte del Guardián Ecológico con medallas, puntos XP y sellos de ruta. |

### 7.3 Motor Nativo Rust (`rust/`)

Funciones exportadas en la ABI C (`mobile/third_party/huaguruncho_core/huaguruncho_core.h`) y utilizadas tanto por Django como por Flutter:

- `h360_version` / `h360_free_string`: versión y gestión segura de memoria.
- `h360_haversine_km` / `h360_haversine_meters` / `h360_estimated_duration_minutes`: cálculos geodésicos y estimación de tiempo (regla de Naismith ajustada por altitud).
- `h360_parse_gpx_json`: parsing XML en streaming de archivos GPX.
- `h360_simplify_rdp_json`: simplificación iterativa Ramer-Douglas-Peucker para tracks extensos.
- `h360_evaluate_telemetry_json`: evaluación de telemetría GPS en vivo y detección de desvío de ruta.
- `h360_extract_exif_file_json`: lectura rápida de metadatos EXIF de panoramas.
- `h360_optimize_evidence_image_json`: optimización nativa de imágenes de evidencia.
- `h360_build_offline_zip_json` / `h360_compute_file_hashes_json`: empaquetado ZIP offline y cálculo de hashes SHA-256 y BLAKE3.
- `h360_audit_huella_cero_json`: auditoría de balance de residuos y sello criptográfico (`H360-...`).
- `h360_sign_eco_report_json`: firma y código de verificación para eco-reportes (`ECO360-...`).

Endpoints HTTP expuestos por `huaguruncho_server` (`0.0.0.0:8081`):

- `GET /health`
- `POST /api/v1/rust/gpx/analyze`
- `POST /api/v1/rust/telemetry/evaluate`
- `POST /api/v1/rust/huella-cero/audit`
- `POST /api/v1/rust/reports/sign`
- `POST /api/v1/rust/packages/verify`

---

## 8. Modelo de Datos y Persistencia Dual

### 8.1 Entidades principales en Backend (Django ORM)

- **Cuentas (`accounts`)**: `User`.
- **Turismo y operación (`tourism`)**: `Route`, `TourScene`, `Hotspot`, `PointOfInterest`, `SafetyRecommendation`, `BiodiversitySpecies`, `MountainWeatherStation`, `WeatherAlert`, `AudioGuide`, `CommunityService`, `CommunityServiceReview`, `EmergencyContact`, `CommunityPost`, `GuardianBadge`, `TrailPassportStamp`, `MunicipalNotice`, `TrekkingExpedition`, `CheckpointVisitorLog`.
- **Reportes ambientales (`environmental_reports`)**: `EnvironmentalReport`, `ReportEvidence`.
- **Paquetes offline (`offline_packages`)**: `OfflinePackage`.
- **Portal público (`landing`)**: `LandingHeroConfig`, `LandingMetric`, `LandingFeature`, `LandingWaypoint`, `LandingExperience`, `LandingFAQ`, `LandingAudioGuide`.

### 8.2 Base de datos local en la App Móvil (Drift / SQLite, `schemaVersion = 3`)

Archivo local: `huaguruncho_360.sqlite` en el directorio privado de la aplicación.

| Tabla | Propósito |
| :--- | :--- |
| `LocalRoutes` | Rutas descargadas, versión del paquete y fecha de descarga. |
| `LocalScenes` | Escenas 360° locales, rutas a panorama/miniatura, coordenadas, altitud (`altitudeMasl`), `heading`, `initialYaw` y `initialPitch`. |
| `LocalHotspots` | Hotspots vinculados a escenas, ángulos de llegada (`targetYaw`, `targetPitch`), imagen, audio e icono. |
| `PendingReports` | Cola offline de eco-reportes con `localUuid`, ruta local de fotografía y estado (`pending`, `syncing`, `synced`, `failed`). |
| `SafetyChecklists` | Estado persistente del checklist de equipamiento y salud. |
| `LocalCheckpointRegistrations` | Registro offline-first del Puesto de Control de Guardaparques (entrada, inventario de residuos de subida/bajada, estado de cumplimiento y sincronización). |

---

## 9. Principales Endpoints de la API REST (`/api/v1/`)

| Grupo | Endpoint(s) representativos | Función |
| :--- | :--- | :--- |
| **Salud** | `GET /health/`, `GET /api/v1/health/` | Verificación operativa para contenedores y monitoreo |
| **Autenticación** | `POST /auth/register/`, `POST /auth/login/`, `POST /auth/google/`, `POST /auth/refresh/`, `GET/PATCH /auth/profile/`, `DELETE /auth/delete-account/` | Registro, login clásico y Google Sign-In, rotación JWT, perfil y eliminación de cuenta |
| **Rutas y 360°** | `GET /routes/`, `GET /routes/{uuid}/`, `GET /scenes/`, `GET /hotspots/`, `GET /points-of-interest/` | Consulta de rutas, GPX/GeoJSON, escenas y hotspots |
| **Paquetes offline** | `GET /routes/{uuid}/offline-package/`, `GET /routes/{uuid}/offline-package/download/` | Manifiesto JSON y descarga del ZIP con checksum |
| **Seguridad y clima** | `GET /safety-recommendations/`, `GET /weather-stations/`, `GET /weather-alerts/`, `GET /emergency-contacts/` | Seguridad, telemetría calibrada y rescate |
| **Cultura y comunidad** | `GET /biodiversity/`, `GET /audio-guides/`, `GET /community-services/`, `GET/POST /service-reviews/`, `GET/POST /community-posts/`, `GET /municipal-notices/` | Biodiversidad, relatos, emprendimientos y avisos |
| **Gamificación** | `GET /badges/`, `GET /passport-stamps/` | Medallas y sellos del Pasaporte del Guardián |
| **Expediciones y Garita** | `GET/POST /expeditions/`, `GET/POST /checkpoint-entries/`, `POST /checkpoint-entries/sync-batch/` | Bitácora y control Huella Cero offline-first |
| **Eco-reportes** | `GET/POST /environmental-reports/`, `GET /environmental-reports/me/`, `POST /environmental-reports/sync-batch/`, `POST /environmental-reports/{uuid}/evidences/`, `/admin/environmental-reports/` | Captura, evidencia fotográfica, sincronización idempotente y atención municipal |
| **Analítica** | `GET /analytics/overview/` | Métricas consolidadas de operación |

---

## 10. Seguridad, Integridad y Rendimiento

- **Autenticación y autorización**: JWT con expiración configurable (`ACCESS_TOKEN_LIFETIME` 60 min, `REFRESH_TOKEN_LIFETIME` 7 días, `ROTATE_REFRESH_TOKENS = True`), verificación de tokens de Google OAuth con lista configurable de `GOOGLE_OAUTH_CLIENT_IDS` y permisos basados en roles.
- **Protección HTTP**: Control de tasa (*throttling* por defecto `120/minute` anónimo y `600/minute` autenticado), listas explícitas de `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS` y `CORS_ALLOWED_ORIGINS`.
- **Optimización de multimedia**: Redimensionado automático de panoramas 360° (máx. 4096 px ancho, JPEG progresivo Q86) para evitar fallos `MAX_TEXTURE_SIZE` en GPUs móviles, generación de miniaturas de escena (640×320) y miniaturas cuadradas de hotspot (256 px), y optimización de evidencias/portadas (máx. 1920 px). Límite de subida configurable hasta 150 MB (panoramas, videos y APK).
- **Integridad de datos offline**: Deduplicación por `local_uuid`, reemplazo atómico de escenas y hotspots en Drift al re-descargar una ruta, checksum SHA-256/BLAKE3 en paquetes ZIP y sellos criptográficos `H360-` / `ECO360-`.
- **Variables sensibles**: Los secretos de producción (`.env`, claves, contraseñas de BD) están excluidos del control de versiones mediante `.gitignore`.

---

## 11. Estructura del Repositorio

```text
huaguruncho/
├── README.md                          # Guía rápida de presentación y arranque
├── MEMORIA_DESCRIPTIVA.md             # Memoria descriptiva técnica y funcional del proyecto
├── docker-compose.yml                 # Orquestación local (db + backend + rust_engine)
├── docker-compose.coolify.yml         # Orquestación optimizada para Coolify
├── pyrightconfig.json                 # Configuración de análisis estático Python
├── deploy/
│   ├── docker-compose.prod.yml        # Orquestación de producción
│   └── nginx/                         # Configuraciones Nginx (dominio y contenedor)
├── rust/
│   ├── Cargo.toml                     # Workspace Rust 2.0.0
│   ├── Dockerfile                     # Contenedor del microservicio Rust
│   ├── huaguruncho_core/              # Motor nativo (geo, media, packaging, crypto, ffi)
│   └── huaguruncho_server/            # Servidor HTTP Axum + Tokio (puerto 8081)
├── backend/
│   ├── Dockerfile / entrypoint.sh     # Empaquetado y arranque del backend
│   ├── manage.py / requirements/      # CLI Django y dependencias por entorno
│   ├── schema.yaml                    # Esquema OpenAPI exportado
│   ├── config/                        # Settings (base/local/production), URLs, WSGI/ASGI
│   ├── apps/
│   │   ├── common/                    # Base, permisos, optimizador de imagen, rust_bridge
│   │   ├── accounts/                  # Usuario personalizado, roles, JWT y Google Sign-In
│   │   ├── tourism/                   # Rutas, 360°, Studio, GPX, clima, comunidad, garita
│   │   ├── environmental_reports/     # Eco-reportes y sincronización idempotente
│   │   ├── offline_packages/          # Manifiestos y generador ZIP offline
│   │   └── landing/                   # Landing Page pública, CMS y endpoints HTMX
│   ├── templates/                     # Plantillas HTML (admin, Studio 360° y landing)
│   ├── static/                        # CSS/JS de admin y Studio 360°
│   └── tests/                         # Suite de pruebas unitarias e integración
└── mobile/
    ├── pubspec.yaml                   # Dependencias y assets Flutter
    ├── third_party/huaguruncho_core/  # Cabecera C ABI del motor Rust
    ├── tool/ffigen.dart               # Generación de bindings FFI para Dart
    ├── assets/                        # Imágenes, panoramas, visor WebGL 360° y mock offline
    ├── lib/
    │   ├── app/                       # Configuración de app y GoRouter
    │   ├── core/                      # Drift SQLite, Dio, RustCoreService, Sync, tema, widgets
    │   ├── features/                  # 12 módulos funcionales (auth, tours, checkpoint, etc.)
    │   └── src/third_party/           # Bindings FFI generados
    └── test/                          # Pruebas unitarias y de widgets Flutter
```

---

## 12. Instalación, Ejecución y Despliegue

### 12.1 Backend local (Django)

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_huaguruncho
python manage.py runserver 0.0.0.0:8000
```

Accesos locales:
- Portal Web: `http://localhost:8000/`
- Panel Administrativo / Studio 360°: `http://localhost:8000/admin/`
- Swagger UI: `http://localhost:8000/api/docs/`
- ReDoc: `http://localhost:8000/api/redoc/`

### 12.2 Motor Rust (opcional en desarrollo local, incluido en Docker)

```bash
cd rust
cargo build --release
cargo test
```

### 12.3 Aplicación Móvil (Flutter)

```bash
cd mobile
flutter pub get
flutter run
```

Compilación de APK de producción apuntando a una API específica:

```bash
flutter build apk --release --dart-define=API_URL=https://apih.aquienpasco.com/api/v1
```

### 12.4 Despliegue con Docker Compose

```bash
docker compose up -d --build
```

Para producción con Coolify o VPS + Nginx/SSL, consultar `docker-compose.coolify.yml`, `deploy/docker-compose.prod.yml` y `deploy/nginx/`.

---

## 13. Aseguramiento de Calidad y Pruebas Automatizadas

El repositorio incluye pruebas distribuidas en sus tres capas principales:

- **Backend Django** (`backend/tests/` y `backend/apps/landing/tests.py`):
  - `test_auth.py` — Registro, login y tokens JWT.
  - `test_tourism.py` — Rutas, escenas y catálogo turístico.
  - `test_admin.py` y `test_all_admin_and_api.py` — Integridad del admin y endpoints REST.
  - `test_route_studio.py` — Operaciones del Studio 360° y gestión GPX.
  - `test_offline_sync.py` — Manifiestos y descarga de paquetes offline.
  - `test_reports_sync.py` — Sincronización batch idempotente de eco-reportes.
  - `test_new_operations.py` — Operaciones de alta montaña y control de garita.
  - `test_weather_sync.py` — Sincronización y calibración meteorológica.
  - `test_image_optimizer_and_media.py` — Optimización de panoramas y miniaturas.
  - `test_rust_engine.py` — Integración del puente FFI hacia Rust.
  - `test_playwright_landing.py` y `apps/landing/tests.py` — Pruebas de portal web y CMS.
- **Aplicación Móvil Flutter** (`mobile/test/`):
  - `model_test.dart`, `widget_test.dart`, `bottom_nav_bar_test.dart`.
  - `google_auth_test.dart` — Flujo de autenticación con Google.
  - `offline_tour_sync_test.dart` y `report_sync_test.dart` — Sincronización offline-first.
  - `advanced_features_test.dart`, `new_features_test.dart`, `high_mountain_operations_test.dart`.
  - `rust_core_service_test.dart` — Integración FFI con el motor nativo Rust.
- **Motor Rust** (`rust/huaguruncho_core/src/lib.rs`):
  - `test_haversine_and_naismith`, `test_iterative_rdp_simplification`, `test_parse_gpx_xml_streaming`, `test_live_telemetry_evaluation`, `test_huella_cero_cryptographic_audit`.

---

## 14. Limpieza de Código y Estándares de Entrega

Con fines de evaluación académica/técnica y entrega en repositorio o paquete comprimido:

- El código fuente del proyecto ha sido depurado de **comentarios innecesarios, notas temporales y bloques explicativos redundantes** en Python, Dart, Rust, JavaScript, CSS, HTML y archivos de configuración.
- Se han preservado únicamente directivas técnicas indispensables para ejecución/herramientas (como shebangs `#!/bin/sh`, `#!/usr/bin/env python`), licencias/cabeceras legales en la interfaz C ABI y archivos autogenerados o migraciones de base de datos (`migrations/*.py`, `*.g.dart`) para garantizar reproducibilidad exacta.
- Para generar un archivo comprimido limpio para entrega (excluyendo entornos virtuales, `.env`, bases de datos locales, cachés y compilaciones), se recomienda empaquetar el estado versionado con:

```bash
git archive --format=zip --output=../huaguruncho_360.zip HEAD
```

---

## 15. Limitaciones Conocidas y Hoja de Ruta (Fase 2)

- **Mapas vectoriales sin conexión**: Actualmente los trazos GPX/GeoJSON funcionan offline, mientras que las teselas de mapas externos requieren caché o conectividad; para Fase 2 se prevé empaquetar mapas vectoriales locales (MBTiles / Mapbox offline).
- **Notificaciones Push**: Integración futura con Firebase Cloud Messaging para alertas climáticas y de rescate en tiempo real cuando exista conectividad.
- **Firma de release Android y Application ID definitivo**: Configurar `signingConfig` propio y el identificador de paquete final en `mobile/android/app/build.gradle.kts` antes de la publicación en Google Play Store.
- **Ampliación de cobertura de campo**: Incorporación progresiva de nuevos panoramas equirectangulares 360° reales de alta resolución y audioguías narradas por pobladores locales en quechua central y español.
- **Telemetría ambiental avanzada**: Integración opcional con estaciones meteorológicas físicas instaladas en Huachón y paneles analíticos de impacto ecológico por temporada.

---

*Documento elaborado como memoria descriptiva técnica y funcional del proyecto **HUAGURUNCHO 360°** — Huachón, Pasco, Perú.*
