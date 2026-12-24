"""
Common API and system views for HUAGURUNCHO 360.
"""
import mimetypes
import os
import re
from pathlib import Path

from django.db import connection
from django.utils import timezone
from django.utils._os import safe_join
from django.utils.http import http_date
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers

from .rust_bridge import is_rust_engine_available, rust_engine_version
from django.views.static import serve
from django.http import Http404, HttpResponse, StreamingHttpResponse

RANGE_HEADER_RE = re.compile(r'bytes=(?P<start>\d*)-(?P<end>\d*)$')


def _file_range_iterator(file_path, start, length, chunk_size=64 * 1024):
    """Genera fragmentos de bytes desde start por length bytes."""
    remaining = length
    with open(file_path, 'rb') as f:
        f.seek(start)
        while remaining > 0:
            chunk = f.read(min(chunk_size, remaining))
            if not chunk:
                break
            remaining -= len(chunk)
            yield chunk


def _apply_media_headers(response):
    response["Access-Control-Allow-Origin"] = "*"
    response["Access-Control-Allow-Methods"] = "GET, HEAD, OPTIONS"
    response["Access-Control-Allow-Headers"] = "Range, Content-Type, Authorization"
    response["Access-Control-Expose-Headers"] = "Content-Range, Accept-Ranges, Content-Length"
    response["Accept-Ranges"] = "bytes"
    if response.status_code in (200, 206):
        response["Cache-Control"] = "public, max-age=86400"
    return response


def media_serve(request, path, document_root=None, show_indexes=False):
    """
    Sirve archivos de media con soporte de peticiones HTTP Range (206 Partial Content),
    cabeceras CORS permisivas y cacheado optimizado para video HTML5, audio y texturas 360.
    """
    if request.method == "OPTIONS":
        return _apply_media_headers(HttpResponse(status=200))

    range_header = request.META.get("HTTP_RANGE", "").strip()
    if range_header and document_root:
        full_path = Path(safe_join(document_root, path))
        if not full_path.exists() or full_path.is_dir():
            raise Http404("Archivo no encontrado.")

        file_size = full_path.stat().st_size
        match = RANGE_HEADER_RE.match(range_header)
        if not match or file_size == 0:
            response = HttpResponse(status=416)
            response["Content-Range"] = f"bytes */{file_size}"
            return _apply_media_headers(response)

        start_str, end_str = match.group("start"), match.group("end")
        if start_str == "" and end_str == "":
            response = HttpResponse(status=416)
            response["Content-Range"] = f"bytes */{file_size}"
            return _apply_media_headers(response)

        if start_str == "":
            # Suffix range: bytes=-N
            suffix = int(end_str)
            if suffix <= 0:
                response = HttpResponse(status=416)
                response["Content-Range"] = f"bytes */{file_size}"
                return _apply_media_headers(response)
            start = max(file_size - suffix, 0)
            end = file_size - 1
        else:
            start = int(start_str)
            end = int(end_str) if end_str != "" else file_size - 1
            if start >= file_size or end < start:
                response = HttpResponse(status=416)
                response["Content-Range"] = f"bytes */{file_size}"
                return _apply_media_headers(response)
            end = min(end, file_size - 1)

        length = end - start + 1
        content_type, _ = mimetypes.guess_type(str(full_path))
        content_type = content_type or "application/octet-stream"

        if request.method == "HEAD":
            response = HttpResponse(status=206, content_type=content_type)
        else:
            response = StreamingHttpResponse(
                _file_range_iterator(full_path, start, length),
                status=206,
                content_type=content_type,
            )

        response["Content-Range"] = f"bytes {start}-{end}/{file_size}"
        response["Content-Length"] = str(length)
        response["Last-Modified"] = http_date(os.path.getmtime(full_path))
        return _apply_media_headers(response)

    response = serve(request, path, document_root=document_root, show_indexes=show_indexes)
    return _apply_media_headers(response)


class HealthCheckView(APIView):
    """
    Healthcheck endpoint para orquestadores (Docker, Kubernetes, AWS, Nginx).
    Verifica conectividad a la base de datos y disponibilidad del motor nativo.
    """
    permission_classes = [permissions.AllowAny]

    @extend_schema(
        summary="Verificación de estado de salud del sistema",
        description="Retorna el estado de la API, conectividad de base de datos y motor nativo.",
        responses={
            200: inline_serializer(
                name='HealthCheckResponse',
                fields={
                    'status': serializers.CharField(),
                    'timestamp': serializers.DateTimeField(),
                    'database': serializers.CharField(),
                    'service': serializers.CharField(),
                    'version': serializers.CharField(),
                    'domain': serializers.CharField(),
                    'rust_engine': serializers.DictField(),
                }
            )
        }
    )
    def get(self, request):
        db_status = "operational"
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1;")
                cursor.fetchone()
        except Exception:
            db_status = "unhealthy"
            return Response(
                {
                    "status": "unhealthy",
                    "timestamp": timezone.now().isoformat(),
                    "database": db_status,
                    "service": "huaguruncho-api",
                    "domain": "apih.aquienpasco.com",
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        return Response(
            {
                "status": "ok",
                "timestamp": timezone.now().isoformat(),
                "database": db_status,
                "service": "huaguruncho-api",
                "version": "1.0.0",
                "domain": "apih.aquienpasco.com",
                "rust_engine": {
                    "available": is_rust_engine_available(),
                    "version": rust_engine_version(),
                },
            },
            status=status.HTTP_200_OK,
        )


class RootHealthCheckView(HealthCheckView):
    """
    Healthcheck interno para orquestadores Docker / K8s / ALB (excluido de OpenAPI).
    """
    @extend_schema(exclude=True)
    def get(self, request):
        return super().get(request)

