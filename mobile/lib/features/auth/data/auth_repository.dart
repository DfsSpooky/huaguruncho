import 'dart:async';
import 'package:dio/dio.dart';
import 'package:google_sign_in/google_sign_in.dart';
import '../../../core/constants/api_endpoints.dart';
import '../../../core/network/api_exceptions.dart';
import '../../../core/network/dio_client.dart';
import '../../../core/storage/secure_storage_service.dart';
import '../domain/user_model.dart';

class AuthCancelledException implements Exception {
  const AuthCancelledException();

  @override
  String toString() => 'Inicio de sesión con Google cancelado.';
}

class AuthRepository {
  final DioClient _dioClient;
  final SecureStorageService _storage;

  static Future<void>? _googleInitFuture;
  static Future<void>? _pendingGoogleSignOut;

  AuthRepository({
    required DioClient dioClient,
    required SecureStorageService storage,
  })  : _dioClient = dioClient,
        _storage = storage;

  Future<void> _ensureGoogleInitialized() {
    return _googleInitFuture ??= GoogleSignIn.instance
        .initialize(serverClientId: ApiEndpoints.googleWebClientId)
        .catchError((Object error) {
      _googleInitFuture = null;
      throw error;
    });
  }

  Future<void> _signOutGoogleInBackground({bool disconnect = false}) async {
    try {
      await _ensureGoogleInitialized();
      if (disconnect) {
        await GoogleSignIn.instance
            .disconnect()
            .timeout(const Duration(seconds: 3));
      } else {
        await GoogleSignIn.instance
            .signOut()
            .timeout(const Duration(seconds: 3));
      }
    } catch (_) {
      // Ignoramos fallos o timeouts del SDK en logout/delete (p. ej. sin conexión)
    }
  }

  Future<UserModel> loginWithGoogle() async {
    try {
      if (_pendingGoogleSignOut != null) {
        await _pendingGoogleSignOut;
        _pendingGoogleSignOut = null;
      }

      await _ensureGoogleInitialized();
      final GoogleSignInAccount account =
          await GoogleSignIn.instance.authenticate();

      final String? idToken = account.authentication.idToken;
      if (idToken == null || idToken.isEmpty) {
        throw ApiException(
          message:
              'Google no devolvió un token de identidad válido. Verifica la configuración OAuth.',
        );
      }

      final response = await _dioClient.dio.post(
        ApiEndpoints.googleLogin,
        data: {'id_token': idToken},
      );

      final data = response.data;
      final user = UserModel.fromJson(data['user']);
      final tokens = data['tokens'];

      await Future.wait([
        _storage.saveTokens(
          accessToken: tokens['access'],
          refreshToken: tokens['refresh'],
        ),
        _storage.saveUserData(
          id: user.id,
          email: user.email,
          fullName: user.fullName,
          role: user.role,
        ),
      ]);

      return user;
    } on GoogleSignInException catch (e) {
      if (e.code == GoogleSignInExceptionCode.canceled ||
          e.code == GoogleSignInExceptionCode.interrupted) {
        throw const AuthCancelledException();
      }
      throw ApiException(
        message: _mapGoogleSignInError(e),
      );
    } on DioException catch (e) {
      throw ApiException.fromDioException(e);
    }
  }

  String _mapGoogleSignInError(GoogleSignInException error) {
    switch (error.code) {
      case GoogleSignInExceptionCode.clientConfigurationError:
        return 'Configuración de Google Sign-In incompleta (revisa SHA-1 y Client ID).';
      case GoogleSignInExceptionCode.providerConfigurationError:
        return 'Servicios de Google Play no disponibles o desactualizados en este dispositivo.';
      case GoogleSignInExceptionCode.uiUnavailable:
        return 'No se pudo mostrar la ventana de cuentas de Google.';
      default:
        return error.description ??
            'No se pudo iniciar sesión con Google (${error.code.name}).';
    }
  }

  Future<UserModel?> refreshProfile() async {
    final hasSession = await _storage.hasValidSession();
    if (!hasSession) return null;

    try {
      final response = await _dioClient.dio.get(ApiEndpoints.profile);
      final user = UserModel.fromJson(response.data);
      await _storage.saveUserData(
        id: user.id,
        email: user.email,
        fullName: user.fullName,
        role: user.role,
      );
      return user;
    } on DioException catch (e) {
      if (e.response?.statusCode == 401) {
        await _storage.clearSession();
        return null;
      }
      rethrow;
    }
  }

  Future<UserModel?> getSavedUser() async {
    final data = await _storage.getUserData();
    if (data['id'] != null && data['email'] != null) {
      return UserModel(
        id: int.parse(data['id']!),
        email: data['email']!,
        fullName: data['full_name'] ?? '',
        role: data['role'] ?? 'turista',
      );
    }
    return null;
  }

  Future<void> logout() async {
    await _storage.clearSession();
    _pendingGoogleSignOut = _signOutGoogleInBackground();
    unawaited(_pendingGoogleSignOut);
  }

  Future<void> deleteAccount() async {
    try {
      await _dioClient.dio.delete(ApiEndpoints.deleteAccount);
      await _storage.clearSession();
      _pendingGoogleSignOut = _signOutGoogleInBackground(disconnect: true);
      unawaited(_pendingGoogleSignOut);
    } on DioException catch (e) {
      throw ApiException.fromDioException(e);
    }
  }
}
