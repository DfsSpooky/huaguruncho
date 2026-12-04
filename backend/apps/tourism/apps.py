from django.apps import AppConfig


class TourismConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'apps.tourism'
    verbose_name = 'Turismo y Rutas 360'

    def ready(self):
        from . import signals  # noqa: F401
