from django.conf import settings
from django.contrib.auth import authenticate
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token as google_id_token
from rest_framework import serializers
from rest_framework_simplejwt.tokens import RefreshToken
from .models import User


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'email', 'full_name', 'phone', 'role', 'date_joined')
        read_only_fields = ('id', 'role', 'date_joined')


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ('id', 'email', 'password', 'full_name', 'phone')

    def create(self, validated_data):
        user = User.objects.create_user(
            email=validated_data['email'],
            password=validated_data['password'],
            full_name=validated_data['full_name'],
            phone=validated_data.get('phone', ''),
            role=User.Role.TURISTA
        )
        return user


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)

    def validate(self, attrs):
        email = attrs.get('email')
        password = attrs.get('password')

        if email and password:
            user = authenticate(request=self.context.get('request'), email=email, password=password)
            if not user:
                raise serializers.ValidationError('Credenciales inválidas. Verifica tu correo y contraseña.')
            if not user.is_active:
                raise serializers.ValidationError('Esta cuenta ha sido desactivada.')
        else:
            raise serializers.ValidationError('Debe incluir "email" y "password".')

        attrs['user'] = user
        return attrs


class GoogleLoginSerializer(serializers.Serializer):
    id_token = serializers.CharField(write_only=True)

    def validate(self, attrs):
        raw_token = (attrs.get('id_token') or '').strip()
        if not raw_token:
            raise serializers.ValidationError({'id_token': 'El token de Google es obligatorio.'})

        allowed_client_ids = [
            cid.strip()
            for cid in getattr(settings, 'GOOGLE_OAUTH_CLIENT_IDS', [])
            if cid and cid.strip()
        ]
        primary_client_id = getattr(settings, 'GOOGLE_OAUTH_CLIENT_ID', '').strip()
        if primary_client_id and primary_client_id not in allowed_client_ids:
            allowed_client_ids.append(primary_client_id)

        if not allowed_client_ids:
            raise serializers.ValidationError('Google OAuth no está configurado en el servidor.')

        try:
            idinfo = google_id_token.verify_oauth2_token(
                raw_token,
                google_requests.Request(),
            )
        except ValueError as exc:
            raise serializers.ValidationError(f'Token de Google inválido o expirado: {exc}')

        if idinfo.get('iss') not in ('accounts.google.com', 'https://accounts.google.com'):
            raise serializers.ValidationError('Emisor de token de Google no válido.')

        if idinfo.get('aud') not in allowed_client_ids:
            raise serializers.ValidationError('El token de Google no corresponde a esta aplicación.')

        if not idinfo.get('email_verified'):
            raise serializers.ValidationError('Tu cuenta de Google debe tener el correo verificado.')

        raw_email = idinfo.get('email')
        if not raw_email:
            raise serializers.ValidationError('Google no devolvió un correo electrónico.')

        email = User.objects.normalize_email(raw_email)
        full_name = (idinfo.get('name') or '').strip() or email.split('@')[0]

        user = User.objects.filter(email__iexact=email).first()
        created = False
        if user is None:
            user = User.objects.create_user(
                email=email,
                password=None,
                full_name=full_name,
                role=User.Role.TURISTA,
            )
            created = True
        else:
            if not user.is_active:
                raise serializers.ValidationError('Esta cuenta ha sido desactivada.')
            if not user.full_name and full_name:
                user.full_name = full_name
                user.save(update_fields=['full_name'])

        attrs['user'] = user
        attrs['created'] = created
        return attrs


class AuthResponseSerializer(serializers.Serializer):
    user = UserSerializer()
    tokens = serializers.DictField()
