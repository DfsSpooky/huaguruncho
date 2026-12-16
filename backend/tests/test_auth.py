from unittest.mock import patch
from django.test import TestCase
from django.urls import reverse
from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APIClient

User = get_user_model()


class AuthAPITests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.register_url = reverse('api-v1:accounts:register')
        self.login_url = reverse('api-v1:accounts:login')
        self.profile_url = reverse('api-v1:accounts:profile')

        self.user_data = {
            'email': 'turista@test.pe',
            'password': 'PasswordSegura123!',
            'full_name': 'Turista de Prueba',
            'phone': '+51987123456'
        }

    def test_register_user_success(self):
        response = self.client.post(self.register_url, self.user_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('tokens', response.data)
        self.assertIn('access', response.data['tokens'])
        self.assertIn('refresh', response.data['tokens'])
        self.assertEqual(response.data['user']['email'], 'turista@test.pe')
        self.assertEqual(response.data['user']['role'], 'turista')

    def test_login_user_success(self):
        # Primero crear usuario
        user = User.objects.create_user(
            email='turista@test.pe',
            password='PasswordSegura123!',
            full_name='Turista de Prueba'
        )

        login_data = {
            'email': 'turista@test.pe',
            'password': 'PasswordSegura123!'
        }
        response = self.client.post(self.login_url, login_data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('tokens', response.data)
        self.assertIn('access', response.data['tokens'])

    def test_profile_authenticated(self):
        user = User.objects.create_user(
            email='turista@test.pe',
            password='PasswordSegura123!',
            full_name='Turista de Prueba'
        )
        self.client.force_authenticate(user=user)
        response = self.client.get(self.profile_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['email'], 'turista@test.pe')

    @patch('apps.accounts.serializers.google_id_token.verify_oauth2_token')
    def test_google_login_creates_user_and_preserves_promoted_role(self, mock_verify):
        google_url = reverse('api-v1:accounts:google_login')
        mock_verify.return_value = {
            'iss': 'https://accounts.google.com',
            'aud': '43693750415-nobkgp0bicr69mofe531t0ma39r2rv9r.apps.googleusercontent.com',
            'email': 'nuevo.visitante@gmail.com',
            'email_verified': True,
            'name': 'Visitante Google',
        }

        response = self.client.post(google_url, {'id_token': 'fake-google-id-token'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data['created'])
        self.assertEqual(response.data['user']['role'], User.Role.TURISTA)
        self.assertIn('access', response.data['tokens'])

        # Simular que desde el Admin se promueve a Guardaparque / Guardabosques
        user = User.objects.get(email='nuevo.visitante@gmail.com')
        self.assertFalse(user.has_usable_password())
        user.role = User.Role.GUARDAPARQUE
        user.save(update_fields=['role'])

        # Al volver a iniciar sesión con Google, mantiene su nuevo rol
        response2 = self.client.post(google_url, {'id_token': 'fake-google-id-token'}, format='json')
        self.assertEqual(response2.status_code, status.HTTP_200_OK)
        self.assertFalse(response2.data['created'])
        self.assertEqual(response2.data['user']['role'], User.Role.GUARDAPARQUE)

    @patch('apps.accounts.serializers.google_id_token.verify_oauth2_token')
    def test_google_login_rejects_wrong_audience(self, mock_verify):
        google_url = reverse('api-v1:accounts:google_login')
        mock_verify.return_value = {
            'iss': 'https://accounts.google.com',
            'aud': 'wrong-client-id.apps.googleusercontent.com',
            'email': 'otro@gmail.com',
            'email_verified': True,
            'name': 'Otro',
        }

        response = self.client.post(google_url, {'id_token': 'fake-google-id-token'}, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_delete_account_requires_auth_and_deletes_user(self):
        delete_url = reverse('api-v1:accounts:delete_account')

        unauth_resp = self.client.delete(delete_url)
        self.assertEqual(unauth_resp.status_code, status.HTTP_401_UNAUTHORIZED)

        user = User.objects.create_user(
            email='eliminar@gmail.com',
            password=None,
            full_name='Usuario Eliminar',
            role=User.Role.GUARDAPARQUE,
        )
        self.client.force_authenticate(user=user)
        resp = self.client.delete(delete_url)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertFalse(User.objects.filter(email='eliminar@gmail.com').exists())
