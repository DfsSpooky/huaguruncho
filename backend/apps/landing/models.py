import mimetypes
import re
from urllib.parse import parse_qs, urlparse

from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db import models

YOUTUBE_ID_RE = re.compile(r'^[A-Za-z0-9_-]{11}$')


class LandingHeroConfig(models.Model):
    """
    Configuración central y personalizable del Hero y Descargas de la Landing Page.
    """
    class VideoSource(models.TextChoices):
        NONE = 'none', 'Sin video (oculto)'
        YOUTUBE = 'youtube', 'Enlace de YouTube'
        FILE = 'file', 'Archivo de video subido (MP4 / WebM)'

    class VideoDisplayMode(models.TextChoices):
        BOTH = 'both', 'Sección destacada + botón "Ver video" en el Hero'
        SECTION = 'section', 'Solo sección destacada de video'
        HERO_MODAL = 'hero_modal', 'Solo botón "Ver video" en el Hero (modal)'

    title_line_1 = models.CharField(
        max_length=120,
        default="Explora el Apu Sagrado.",
        verbose_name="Título Principal (Línea 1)"
    )
    title_line_2 = models.CharField(
        max_length=120,
        default="En la Palma de tu Mano.",
        verbose_name="Título Destacado (Línea 2)"
    )
    subtitle = models.TextField(
        default="Descubre los glaciares milenarios y lagunas turquesas del Nevado Huaguruncho (5,742 m) con mapas que funcionan sin internet, visitas virtuales en 360° y asistencia médica para la altura.",
        verbose_name="Subtítulo / Descripción"
    )
    season_badge = models.CharField(
        max_length=150,
        default="Descubre la Joya Glaciar de Pasco • Temporada 2026",
        verbose_name="Insignia de Temporada"
    )
    hero_background_image = models.ImageField(
        upload_to="landing/hero/",
        null=True,
        blank=True,
        verbose_name="Imagen de Fondo del Nevado",
        help_text="Fotografía de alta resolución del Nevado Huaguruncho. Si se deja vacía, se usará la imagen por defecto."
    )
    enable_snow_effect = models.BooleanField(
        default=True,
        verbose_name="Activar Efecto de Partículas de Nieve",
        help_text="Muestra suaves copos de nieve animados en el fondo del Hero."
    )

    # Configuración del Video de la Landing
    video_source = models.CharField(
        max_length=20,
        choices=VideoSource.choices,
        default=VideoSource.NONE,
        verbose_name="Fuente del Video",
        help_text="Elige si el video de la landing será un enlace de YouTube o un archivo subido directamente."
    )
    video_display_mode = models.CharField(
        max_length=20,
        choices=VideoDisplayMode.choices,
        default=VideoDisplayMode.BOTH,
        verbose_name="Dónde Mostrar el Video",
        help_text="Puedes mostrar una sección destacada cinematográfica, un botón en el Hero que abre modal, o ambos."
    )
    video_youtube_url = models.URLField(
        max_length=500,
        blank=True,
        verbose_name="Enlace de YouTube",
        help_text="Pega cualquier URL válida de YouTube (watch?v=..., youtu.be/..., shorts/..., embed/...)."
    )
    video_file = models.FileField(
        upload_to="landing/video/",
        null=True,
        blank=True,
        validators=[FileExtensionValidator(allowed_extensions=['mp4', 'webm', 'mov', 'm4v'])],
        verbose_name="Archivo de Video (MP4 / WebM / MOV)",
        help_text="Recomendado: MP4 (H.264) o WebM optimizado (< 50 MB). Para producción pesada, se sugiere YouTube o CDN/S3."
    )
    video_poster_image = models.ImageField(
        upload_to="landing/video/posters/",
        null=True,
        blank=True,
        verbose_name="Imagen de Portada (Poster / Miniatura)",
        help_text="Opcional: se muestra antes de reproducir el video. Si se deja vacía, YouTube usará su miniatura automática y los archivos subirán la foto del nevado."
    )
    video_title = models.CharField(
        max_length=140,
        blank=True,
        default="Conoce el Nevado Huaguruncho en movimiento",
        verbose_name="Título de la Sección de Video"
    )
    video_subtitle = models.TextField(
        blank=True,
        default="Recorre sus lagunas turquesas, senderos altoandinos y la experiencia real que vivirás con la app Huaguruncho 360°.",
        verbose_name="Subtítulo de la Sección de Video"
    )
    video_autoplay_muted = models.BooleanField(
        default=False,
        verbose_name="Reproducir en bucle sin sonido (solo archivo subido)",
        help_text="Si está activo, el archivo MP4/WebM inicia automáticamente mudo y en bucle con botón flotante para activar el audio."
    )

    # Enlaces de Tiendas y Archivos
    app_store_url = models.URLField(
        max_length=500,
        default="https://apple.com/app-store",
        blank=True,
        verbose_name="Enlace de Apple App Store"
    )
    google_play_url = models.URLField(
        max_length=500,
        default="https://play.google.com/store/apps",
        blank=True,
        verbose_name="Enlace de Google Play Store"
    )
    ios_testflight_url = models.URLField(
        max_length=500,
        blank=True,
        verbose_name="Enlace de iOS TestFlight"
    )
    apk_file = models.FileField(
        upload_to="landing/apk/",
        null=True,
        blank=True,
        verbose_name="Archivo APK de Instalación Directa",
        help_text="Sube el archivo .apk firmado para descarga directa de usuarios Android."
    )
    apk_version = models.CharField(
        max_length=30,
        default="v1.0.4",
        verbose_name="Versión de la App"
    )
    apk_size_mb = models.CharField(
        max_length=30,
        default="48 MB",
        verbose_name="Tamaño del Paquete (e.g. 48 MB)"
    )
    qr_code_image = models.ImageField(
        upload_to="landing/qr/",
        null=True,
        blank=True,
        verbose_name="Imagen de Código QR Personalizado",
        help_text="Sube tu código QR de descarga o déjalo vacío para generarlo automáticamente."
    )
    
    # Estado de la configuración
    is_active = models.BooleanField(
        default=True,
        verbose_name="Configuración Activa"
    )
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Última Modificación")

    class Meta:
        verbose_name = "Configuración Principal (Hero & Tiendas)"
        verbose_name_plural = "Configuraciones Principales"

    def __str__(self):
        return f"Configuración Hero ({self.title_line_1})"

    def clean(self):
        super().clean()
        errors = {}
        if self.video_source == self.VideoSource.YOUTUBE:
            if not self.video_youtube_url:
                errors['video_youtube_url'] = "Ingresa un enlace de YouTube o cambia la fuente del video."
            elif not self.get_youtube_video_id():
                errors['video_youtube_url'] = (
                    "El enlace no parece ser una URL válida de YouTube "
                    "(ej. https://www.youtube.com/watch?v=... o https://youtu.be/...)."
                )
        elif self.video_source == self.VideoSource.FILE:
            if not self.video_file:
                errors['video_file'] = "Sube un archivo de video (MP4, WebM o MOV) o cambia la fuente del video."
        if errors:
            raise ValidationError(errors)

    def get_youtube_video_id(self):
        if not self.video_youtube_url:
            return None
        try:
            parsed = urlparse(self.video_youtube_url.strip())
        except Exception:
            return None
        host = parsed.netloc.lower()
        if host.startswith('www.'):
            host = host[4:]
        if host.startswith('m.'):
            host = host[2:]

        candidate = None
        if host == 'youtu.be':
            parts = [p for p in parsed.path.split('/') if p]
            candidate = parts[0] if parts else None
        elif host in ('youtube.com', 'youtube-nocookie.com'):
            if parsed.path == '/watch':
                candidate = parse_qs(parsed.query).get('v', [None])[0]
            else:
                parts = [p for p in parsed.path.split('/') if p]
                if len(parts) >= 2 and parts[0] in ('embed', 'shorts', 'live', 'v'):
                    candidate = parts[1]

        if candidate and YOUTUBE_ID_RE.match(candidate):
            return candidate
        return None

    def get_youtube_embed_url(self):
        video_id = self.get_youtube_video_id()
        if not video_id:
            return ''
        return f"https://www.youtube-nocookie.com/embed/{video_id}?autoplay=1&rel=0&modestbranding=1&playsinline=1"

    def get_youtube_thumbnail_url(self):
        video_id = self.get_youtube_video_id()
        if not video_id:
            return ''
        return f"https://i.ytimg.com/vi/{video_id}/maxresdefault.jpg"

    def get_youtube_thumbnail_fallback_url(self):
        video_id = self.get_youtube_video_id()
        if not video_id:
            return ''
        return f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg"

    @property
    def video_mime_type(self):
        if not self.video_file:
            return 'video/mp4'
        guessed, _ = mimetypes.guess_type(self.video_file.name)
        if guessed:
            return guessed
        lower_name = self.video_file.name.lower()
        if lower_name.endswith('.webm'):
            return 'video/webm'
        if lower_name.endswith('.mov'):
            return 'video/quicktime'
        return 'video/mp4'

    @property
    def has_active_video(self):
        if self.video_source == self.VideoSource.YOUTUBE:
            return bool(self.get_youtube_video_id())
        if self.video_source == self.VideoSource.FILE:
            return bool(self.video_file)
        return False

    @property
    def show_video_section(self):
        return self.has_active_video and self.video_display_mode in (
            self.VideoDisplayMode.SECTION,
            self.VideoDisplayMode.BOTH,
        )

    @property
    def show_hero_video_button(self):
        return self.has_active_video and self.video_display_mode in (
            self.VideoDisplayMode.HERO_MODAL,
            self.VideoDisplayMode.BOTH,
        )

    @property
    def video_poster_url(self):
        if self.video_poster_image:
            return self.video_poster_image.url
        if self.video_source == self.VideoSource.YOUTUBE:
            return self.get_youtube_thumbnail_url()
        if self.hero_background_image:
            return self.hero_background_image.url
        return ''


class LandingMetric(models.Model):
    """
    Contadores y métricas destacadas de gran escala (e.g. 5,742 m, 100% Offline).
    """
    value = models.CharField(max_length=50, verbose_name="Valor de la Métrica (e.g. 5,742 m)")
    label = models.CharField(max_length=120, verbose_name="Etiqueta Descriptiva")
    color_class = models.CharField(
        max_length=60,
        default="text-white",
        verbose_name="Clase de Color",
        help_text="Opciones: text-white, text-apple-blue, text-apple-gold, text-emerald-400"
    )
    order = models.PositiveIntegerField(default=0, verbose_name="Orden de Aparición")
    is_active = models.BooleanField(default=True, verbose_name="¿Activo?")

    class Meta:
        ordering = ['order']
        verbose_name = "Métrica Destacada"
        verbose_name_plural = "Métricas Destacadas"

    def __str__(self):
        return f"{self.value} - {self.label}"


class LandingFeature(models.Model):
    """
    Tarjetas de beneficios del Bento Grid (Mapas Offline, Soroche, Pasaporte, etc.).
    """
    icon_name = models.CharField(
        max_length=60,
        default="map-pin",
        verbose_name="Nombre de Icono Lucide",
        help_text="Ejemplos: map-pin, heart-pulse, award, compass, shield, database, camera"
    )
    icon_color = models.CharField(
        max_length=40,
        default="text-apple-blue",
        verbose_name="Color de Icono",
        help_text="Opciones: text-apple-blue, text-apple-gold, text-emerald-400, text-rose-400"
    )
    title = models.CharField(max_length=120, verbose_name="Título del Beneficio")
    description = models.TextField(verbose_name="Descripción para el Usuario")
    badge_text = models.CharField(
        max_length=120,
        blank=True,
        verbose_name="Texto de la Insignia Inferior"
    )
    badge_color = models.CharField(
        max_length=60,
        default="emerald",
        verbose_name="Color de la Insignia",
        help_text="emerald, gold, blue, rose"
    )
    order = models.PositiveIntegerField(default=0, verbose_name="Orden de Aparición")
    is_active = models.BooleanField(default=True, verbose_name="¿Activo?")

    class Meta:
        ordering = ['order']
        verbose_name = "Tarjeta de Beneficio (Bento)"
        verbose_name_plural = "Tarjetas de Beneficios (Bento Grid)"

    def __str__(self):
        return self.title


class LandingWaypoint(models.Model):
    """
    Hitos del perfil de elevación interactivo (Huachón, Queñuales, Huascacocha, Mirador Glaciar, Cumbre).
    """
    name = models.CharField(max_length=100, verbose_name="Nombre del Hito")
    altitude_m = models.PositiveIntegerField(verbose_name="Altitud (msnm)")
    distance_km = models.DecimalField(max_digits=5, decimal_places=1, verbose_name="Distancia desde Huachón (km)")
    description = models.CharField(max_length=200, verbose_name="Descripción Breve")
    badge_color = models.CharField(
        max_length=40,
        default="text-apple-blue",
        verbose_name="Color del Texto de Altitud",
        help_text="text-apple-blue, text-apple-gold, text-rose-400, text-emerald-400"
    )
    order = models.PositiveIntegerField(default=0, verbose_name="Orden de la Ruta")

    class Meta:
        ordering = ['order']
        verbose_name = "Hito de Altimetría"
        verbose_name_plural = "Perfil de Altimetría (Hitos)"

    def __str__(self):
        return f"{self.name} ({self.altitude_m} m)"


class LandingExperience(models.Model):
    """
    Gastronomía, hospedajes comunitarios y cultura viva de Huachón.
    """
    icon_or_emoji = models.CharField(max_length=20, default="🍲", verbose_name="Emoji o Icono")
    title = models.CharField(max_length=120, verbose_name="Título de la Experiencia")
    description = models.TextField(verbose_name="Descripción")
    highlight_tag = models.CharField(max_length=120, verbose_name="Etiqueta Destacada (e.g. ⭐ Apoyo local)")
    tag_color = models.CharField(max_length=40, default="text-apple-gold", verbose_name="Color de la Etiqueta")
    order = models.PositiveIntegerField(default=0, verbose_name="Orden de Aparición")
    is_active = models.BooleanField(default=True, verbose_name="¿Activo?")

    class Meta:
        ordering = ['order']
        verbose_name = "Experiencia / Gastronomía de Huachón"
        verbose_name_plural = "Cultura Viva & Gastronomía"

    def __str__(self):
        return self.title


class LandingFAQ(models.Model):
    """
    Preguntas frecuentes para turistas y montañistas.
    """
    question = models.CharField(max_length=250, verbose_name="Pregunta Frecuente")
    answer = models.TextField(verbose_name="Respuesta Detallada")
    order = models.PositiveIntegerField(default=0, verbose_name="Orden de Aparición")
    is_active = models.BooleanField(default=True, verbose_name="¿Activo?")

    class Meta:
        ordering = ['order']
        verbose_name = "Pregunta Frecuente (FAQ)"
        verbose_name_plural = "Preguntas Frecuentes (FAQ)"

    def __str__(self):
        return self.question


class LandingAudioGuide(models.Model):
    """
    Audioguía andina y relatos orales del Apu Huaguruncho.
    """
    title = models.CharField(max_length=150, default="Leyenda del Apu Huaguruncho", verbose_name="Título del Relato")
    narrator = models.CharField(max_length=150, default="Don Eustaquio • Anciano de Huachón", verbose_name="Narrador / Autor")
    languages = models.CharField(max_length=100, default="Quechua Central & Español", verbose_name="Idiomas")
    duration_text = models.CharField(max_length=20, default="03:45", verbose_name="Duración (e.g. 03:45)")
    audio_file = models.FileField(
        upload_to="landing/audio/",
        null=True,
        blank=True,
        verbose_name="Archivo de Audio (MP3 / WAV)",
        help_text="Opcional: sube un archivo de audio real para reproducir en la landing."
    )
    transcript = models.TextField(blank=True, verbose_name="Transcripción del Relato")
    is_active = models.BooleanField(default=True, verbose_name="¿Activo?")

    class Meta:
        verbose_name = "Audioguía Andina"
        verbose_name_plural = "Audioguías Andinas"

    def __str__(self):
        return self.title
