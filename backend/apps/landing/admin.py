from django.contrib import admin
from django.utils.html import format_html, mark_safe
from .models import (
    LandingHeroConfig,
    LandingMetric,
    LandingFeature,
    LandingWaypoint,
    LandingExperience,
    LandingFAQ,
    LandingAudioGuide
)


@admin.register(LandingHeroConfig)
class LandingHeroConfigAdmin(admin.ModelAdmin):
    list_display = (
        'title_line_1',
        'title_line_2',
        'video_status_badge',
        'apk_version',
        'enable_snow_effect',
        'is_active',
        'preview_background',
        'updated_at'
    )
    list_editable = ('is_active', 'enable_snow_effect')
    readonly_fields = ('preview_video_player',)
    fieldsets = (
        ('1. Encabezado Principal & Textos Hero', {
            'fields': (
                'title_line_1',
                'title_line_2',
                'subtitle',
                'season_badge',
            )
        }),
        ('2. Imagen de Fondo del Nevado & Efectos', {
            'fields': (
                'hero_background_image',
                'enable_snow_effect',
            )
        }),
        ('3. Video de la Landing Page (YouTube o Archivo)', {
            'description': (
                'Configura un video promocional para la landing. Puedes usar un enlace de YouTube '
                '(recomendado para videos con audio y streaming rápido) o subir un archivo MP4/WebM.'
            ),
            'fields': (
                'video_source',
                'video_display_mode',
                'video_youtube_url',
                'video_file',
                'video_autoplay_muted',
                'video_poster_image',
                'video_title',
                'video_subtitle',
                'preview_video_player',
            )
        }),
        ('4. Tiendas de Aplicaciones & Descargas', {
            'fields': (
                'app_store_url',
                'google_play_url',
                'ios_testflight_url',
                'apk_file',
                'apk_version',
                'apk_size_mb',
                'qr_code_image',
            )
        }),
        ('5. Control de Publicación', {
            'fields': ('is_active',)
        }),
    )

    class Media:
        js = ('admin/js/landing_video_admin.js',)

    def preview_background(self, obj):
        if obj.hero_background_image:
            return mark_safe(f'<img src="{obj.hero_background_image.url}" style="width: 80px; height: 45px; object-fit: cover; border-radius: 6px;" />')
        return "Por defecto"
    preview_background.short_description = "Fondo Nevado"

    def video_status_badge(self, obj):
        if obj.video_source == LandingHeroConfig.VideoSource.YOUTUBE and obj.get_youtube_video_id():
            return mark_safe(
                '<span style="display:inline-flex;align-items:center;gap:4px;padding:3px 8px;'
                'border-radius:6px;background:#fee2e2;color:#b91c1c;font-weight:700;font-size:11px;'
                'font-family:monospace;">▶ YOUTUBE</span>'
            )
        if obj.video_source == LandingHeroConfig.VideoSource.FILE and obj.video_file:
            return mark_safe(
                '<span style="display:inline-flex;align-items:center;gap:4px;padding:3px 8px;'
                'border-radius:6px;background:#dcfce7;color:#166534;font-weight:700;font-size:11px;'
                'font-family:monospace;">▶ ARCHIVO</span>'
            )
        return mark_safe(
            '<span style="color:#6b7280;font-size:11px;font-family:monospace;">Sin video</span>'
        )
    video_status_badge.short_description = "Video Landing"

    def preview_video_player(self, obj):
        if not obj.pk or not obj.has_active_video:
            return mark_safe(
                '<span style="color:#6b7280;font-size:12px;">'
                'Guarda un enlace de YouTube o un archivo de video para ver la vista previa aquí.'
                '</span>'
            )
        if obj.video_source == LandingHeroConfig.VideoSource.YOUTUBE:
            thumb = obj.video_poster_url or obj.get_youtube_thumbnail_fallback_url()
            embed_url = obj.get_youtube_embed_url()
            return format_html(
                '<div style="max-width:480px;border-radius:12px;overflow:hidden;border:1px solid #2E3134;background:#14171A;">'
                '<div style="position:relative;aspect-ratio:16/9;">'
                '<img src="{}" alt="Miniatura de video" style="width:100%;height:100%;object-fit:cover;display:block;" '
                'onerror="this.src=\'{}\'" />'
                '<a href="{}" target="_blank" rel="noopener" '
                'style="position:absolute;inset:0;display:flex;align-items:center;justify-content:center;'
                'background:rgba(0,0,0,0.28);text-decoration:none;">'
                '<span style="width:56px;height:56px;border-radius:999px;background:#A43716;color:#fff;'
                'display:flex;align-items:center;justify-content:center;font-size:22px;box-shadow:0 8px 24px rgba(0,0,0,0.4);">▶</span>'
                '</a></div>'
                '<div style="padding:8px 12px;display:flex;justify-content:space-between;align-items:center;'
                'font-size:11px;font-family:monospace;color:#cbd5e1;">'
                '<span>YOUTUBE · ID {}</span>'
                '<a href="{}" target="_blank" rel="noopener" style="color:#ff8a65;text-decoration:none;">Abrir embed ↗</a>'
                '</div></div>',
                thumb,
                obj.get_youtube_thumbnail_fallback_url(),
                obj.video_youtube_url,
                obj.get_youtube_video_id(),
                embed_url,
            )
        return format_html(
            '<div style="max-width:480px;border-radius:12px;overflow:hidden;border:1px solid #2E3134;background:#14171A;">'
            '<video controls preload="metadata" poster="{}" style="width:100%;aspect-ratio:16/9;display:block;background:#000;">'
            '<source src="{}" type="{}" />'
            'Tu navegador no soporta la reproducción de video HTML5.'
            '</video>'
            '<div style="padding:8px 12px;display:flex;justify-content:space-between;align-items:center;'
            'font-size:11px;font-family:monospace;color:#cbd5e1;">'
            '<span>ARCHIVO SUBIDO · {}</span>'
            '<a href="{}" target="_blank" rel="noopener" style="color:#4ade80;text-decoration:none;">Ver archivo ↗</a>'
            '</div></div>',
            obj.video_poster_url,
            obj.video_file.url,
            obj.video_mime_type,
            obj.video_mime_type.upper(),
            obj.video_file.url,
        )
    preview_video_player.short_description = "Vista previa del video"


@admin.register(LandingMetric)
class LandingMetricAdmin(admin.ModelAdmin):
    list_display = ('value', 'label', 'color_class', 'order', 'is_active')
    list_editable = ('order', 'is_active', 'color_class')
    search_fields = ('value', 'label')


@admin.register(LandingFeature)
class LandingFeatureAdmin(admin.ModelAdmin):
    list_display = ('title', 'icon_name', 'icon_color', 'badge_text', 'order', 'is_active')
    list_editable = ('order', 'is_active')
    search_fields = ('title', 'description', 'badge_text')


@admin.register(LandingWaypoint)
class LandingWaypointAdmin(admin.ModelAdmin):
    list_display = ('name', 'altitude_m', 'distance_km', 'description', 'badge_color', 'order')
    list_editable = ('order', 'altitude_m', 'distance_km', 'badge_color')
    search_fields = ('name', 'description')


@admin.register(LandingExperience)
class LandingExperienceAdmin(admin.ModelAdmin):
    list_display = ('icon_or_emoji', 'title', 'highlight_tag', 'order', 'is_active')
    list_editable = ('order', 'is_active')
    search_fields = ('title', 'description')


@admin.register(LandingFAQ)
class LandingFAQAdmin(admin.ModelAdmin):
    list_display = ('question', 'order', 'is_active')
    list_editable = ('order', 'is_active')
    search_fields = ('question', 'answer')


@admin.register(LandingAudioGuide)
class LandingAudioGuideAdmin(admin.ModelAdmin):
    list_display = ('title', 'narrator', 'languages', 'duration_text', 'is_active')
    list_editable = ('is_active',)
    search_fields = ('title', 'narrator', 'transcript')
