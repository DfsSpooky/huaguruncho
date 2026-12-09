from django.core.management.base import BaseCommand

from apps.common.image_optimizer import (
    generate_square_thumbnail,
    optimize_standard_image,
)
from apps.tourism.models import Hotspot


class Command(BaseCommand):
    help = (
        "Optimiza fotografías existentes de Hotspots (máx 1920px) y genera "
        "miniaturas cuadradas 256x256 para carga ultrarrápida en el visor móvil 360°."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            '--reoptimize-all',
            action='store_true',
            help='Re-optimiza también las imágenes HD y regenera miniaturas incluso si ya existen.',
        )

    def handle(self, *args, **options):
        reoptimize_all = options['reoptimize_all']
        qs = Hotspot.objects.exclude(media_image='').exclude(media_image__isnull=True)
        total = qs.count()
        updated = 0
        skipped = 0
        errors = 0

        self.stdout.write(f"Procesando {total} hotspots con fotografía...")

        for hotspot in qs.iterator():
            try:
                if not reoptimize_all and hotspot.media_thumbnail:
                    skipped += 1
                    continue

                if reoptimize_all:
                    opt_file, filename = optimize_standard_image(hotspot.media_image)
                    if opt_file:
                        hotspot.media_image.save(filename, opt_file, save=False)

                thumb_file, thumb_name = generate_square_thumbnail(hotspot.media_image)
                if thumb_file:
                    hotspot.media_thumbnail.save(thumb_name, thumb_file, save=False)

                hotspot._skip_image_optimization = True
                hotspot.save(
                    update_fields=['media_image', 'media_thumbnail', 'updated_at']
                    if reoptimize_all
                    else ['media_thumbnail', 'updated_at']
                )
                updated += 1
            except Exception as exc:
                errors += 1
                self.stderr.write(f"Error en hotspot {hotspot.uuid}: {exc}")

        self.stdout.write(
            self.style.SUCCESS(
                f"Listo: {updated} optimizados, {skipped} omitidos, {errors} errores (de {total})."
            )
        )
