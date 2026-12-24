import tempfile
from pathlib import Path

from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, RequestFactory, TestCase
from django.urls import reverse

from apps.common.views import media_serve
from apps.landing.models import LandingHeroConfig
from apps.tourism.models import MountainWeatherStation, Route, TourScene


class LandingPageTests(TestCase):
    def setUp(self):
        self.client = Client()
        # Crear una ruta de prueba
        self.route = Route.objects.create(
            name="Sendero Laguna Huascacocha",
            slug="sendero-laguna-huascacocha",
            description="Hermosa ruta hacia la laguna turquesa del glaciar.",
            difficulty=Route.Difficulty.MODERADA,
            distance_km=9.8,
            estimated_duration_minutes=240,
            elevation_gain_m=850.0,
            max_altitude_m=4250,
            is_active=True,
        )
        self.scene = TourScene.objects.create(
            route=self.route,
            title="Vista Panorámica Huascacocha",
            sequence=1,
            is_active=True,
        )
        self.station = MountainWeatherStation.objects.create(
            name="Estación Huascacocha Test",
            altitude_masl=4250,
            temp_day_celsius=5.0,
            temp_night_celsius=-2.0,
            wind_kmh=15.0,
            is_active=True,
        )

    def test_landing_page_renders_successfully(self):
        """Verifica que la página principal de la landing cargue con código 200 y título correcto."""
        response = self.client.get(reverse('landing:index'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "HUAGURUNCHO")
        self.assertContains(response, "Huaguruncho 360°")

    def test_htmx_route_filter_endpoint(self):
        """Verifica el filtrado HTMX de rutas por dificultad."""
        response = self.client.get(reverse('landing:htmx-routes') + '?difficulty=moderada')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Sendero Laguna Huascacocha")
        
        # Filtro que no coincide
        response_facil = self.client.get(reverse('landing:htmx-routes') + '?difficulty=facil')
        self.assertEqual(response_facil.status_code, 200)
        self.assertContains(response_facil, "No hay rutas para este criterio")

    def test_htmx_safety_advisor_endpoint(self):
        """Verifica el cálculo de altitud y soroche en el asesor de seguridad."""
        response = self.client.post(reverse('landing:htmx-safety-check'), {
            'target_altitude': 4680,
            'experience': 'intermedio',
            'acclimatization_days': 1,
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Telemetría de Oxigenación & Soroche")
        self.assertContains(response, "4680")
        self.assertContains(response, "Riesgo")

    def test_htmx_weather_telemetry_endpoint(self):
        """Verifica la actualización de sensores meteorológicos."""
        response = self.client.get(reverse('landing:htmx-weather-telemetry'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Estación Huascacocha Test")

    def test_htmx_tour_scene_endpoint(self):
        """Verifica el cambio de escena 360 interactiva."""
        response = self.client.get(reverse('landing:htmx-tour-scene') + f'?scene_id={self.scene.id}')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Vista Panorámica Huascacocha")

    def test_htmx_subscribe_endpoint(self):
        """Verifica la suscripción / descarga anticipada."""
        response = self.client.post(reverse('landing:htmx-subscribe'), {
            'email_or_phone': 'montanista@peru.pe',
            'platform': 'android',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Acceso Anticipado Activado")
        self.assertContains(response, "montanista@peru.pe")

    def test_htmx_guardian_stamp_endpoint(self):
        """Verifica la simulación de sello en el pasaporte digital."""
        response = self.client.post(reverse('landing:htmx-guardian-stamp'), {
            'stamp_name': 'Cumbre Nevado Huaguruncho',
            'altitude': '5,742 m s.n.m.',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Cumbre Nevado Huaguruncho")
        self.assertContains(response, "Eco-Puntos")


class LandingVideoConfigTests(TestCase):
    def setUp(self):
        self.client = Client()

    def test_youtube_url_parsing_variants(self):
        variants = [
            ("https://www.youtube.com/watch?v=dQw4w9WgXcQ", "dQw4w9WgXcQ"),
            ("https://youtu.be/dQw4w9WgXcQ?t=12", "dQw4w9WgXcQ"),
            ("https://youtube.com/shorts/dQw4w9WgXcQ", "dQw4w9WgXcQ"),
            ("https://www.youtube.com/embed/dQw4w9WgXcQ", "dQw4w9WgXcQ"),
            ("https://m.youtube.com/watch?v=dQw4w9WgXcQ", "dQw4w9WgXcQ"),
            ("https://example.com/not-youtube", None),
        ]
        for url, expected_id in variants:
            cfg = LandingHeroConfig(
                video_source=LandingHeroConfig.VideoSource.YOUTUBE,
                video_youtube_url=url,
            )
            self.assertEqual(cfg.get_youtube_video_id(), expected_id, msg=f"Failed for {url}")

    def test_validation_requires_matching_video_source(self):
        cfg_yt = LandingHeroConfig(
            video_source=LandingHeroConfig.VideoSource.YOUTUBE,
            video_youtube_url="https://example.com/bad",
        )
        with self.assertRaises(ValidationError) as ctx:
            cfg_yt.clean()
        self.assertIn('video_youtube_url', ctx.exception.message_dict)

        cfg_file = LandingHeroConfig(
            video_source=LandingHeroConfig.VideoSource.FILE,
        )
        with self.assertRaises(ValidationError) as ctx:
            cfg_file.clean()
        self.assertIn('video_file', ctx.exception.message_dict)

    def test_landing_hides_video_when_none(self):
        LandingHeroConfig.objects.create(
            video_source=LandingHeroConfig.VideoSource.NONE,
            is_active=True,
        )
        response = self.client.get(reverse('landing:index'))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'id="video-showcase"')
        self.assertNotContains(response, '@click="openVideoModal()"')

    def test_landing_renders_youtube_section_and_modal_button(self):
        LandingHeroConfig.objects.create(
            video_source=LandingHeroConfig.VideoSource.YOUTUBE,
            video_display_mode=LandingHeroConfig.VideoDisplayMode.BOTH,
            video_youtube_url="https://youtu.be/dQw4w9WgXcQ",
            video_title="Video Test Huaguruncho",
            is_active=True,
        )
        response = self.client.get(reverse('landing:index'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="video-showcase"')
        self.assertContains(response, 'Video Test Huaguruncho')
        self.assertContains(response, 'https://www.youtube-nocookie.com/embed/dQw4w9WgXcQ')
        self.assertContains(response, '>Ver video<')

    def test_landing_renders_uploaded_video_file_autoplay(self):
        with tempfile.TemporaryDirectory() as tmp_media:
            with self.settings(MEDIA_ROOT=tmp_media):
                fake_mp4 = SimpleUploadedFile("demo.mp4", b"0123456789abcdef", content_type="video/mp4")
                LandingHeroConfig.objects.create(
                    video_source=LandingHeroConfig.VideoSource.FILE,
                    video_display_mode=LandingHeroConfig.VideoDisplayMode.SECTION,
                    video_file=fake_mp4,
                    video_autoplay_muted=True,
                    is_active=True,
                )
                response = self.client.get(reverse('landing:index'))
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, 'id="video-showcase"')
                self.assertContains(response, 'toggleBgMute()')
                self.assertContains(response, 'video/mp4')
                self.assertNotContains(response, '>Ver video<')

    def test_media_serve_supports_http_range(self):
        rf = RequestFactory()
        with tempfile.TemporaryDirectory() as tmp_media:
            file_path = Path(tmp_media) / "clip.mp4"
            file_path.write_bytes(b"0123456789abcdefghij")

            req = rf.get("/media/clip.mp4", HTTP_RANGE="bytes=0-4")
            resp = media_serve(req, "clip.mp4", document_root=tmp_media)
            self.assertEqual(resp.status_code, 206)
            self.assertEqual(resp["Content-Range"], "bytes 0-4/20")
            self.assertEqual(resp["Content-Length"], "5")
            self.assertEqual(resp["Accept-Ranges"], "bytes")
            self.assertEqual(b"".join(resp.streaming_content), b"01234")

            bad_req = rf.get("/media/clip.mp4", HTTP_RANGE="bytes=50-60")
            bad_resp = media_serve(bad_req, "clip.mp4", document_root=tmp_media)
            self.assertEqual(bad_resp.status_code, 416)
            self.assertEqual(bad_resp["Content-Range"], "bytes */20")
