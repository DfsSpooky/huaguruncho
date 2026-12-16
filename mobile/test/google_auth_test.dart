import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:huaguruncho_360/core/network/dio_client.dart';
import 'package:huaguruncho_360/core/storage/secure_storage_service.dart';
import 'package:huaguruncho_360/features/auth/data/auth_repository.dart';
import 'package:huaguruncho_360/features/auth/domain/user_model.dart';
import 'package:huaguruncho_360/features/auth/presentation/auth_controller.dart';
import 'package:huaguruncho_360/features/auth/presentation/login_screen.dart';
import 'package:huaguruncho_360/features/home/presentation/profile_screen.dart';

class _FakeAuthRepository extends AuthRepository {
  UserModel? savedUser;
  UserModel? googleUser;
  UserModel? refreshedUser;
  bool cancelLogin = false;
  bool deleteCalled = false;

  _FakeAuthRepository({
    this.savedUser,
    this.googleUser,
    this.refreshedUser,
  }) : super(
          dioClient: DioClient(storageService: SecureStorageService()),
          storage: SecureStorageService(),
        );

  @override
  Future<UserModel?> getSavedUser() async => savedUser;

  @override
  Future<UserModel> loginWithGoogle() async {
    if (cancelLogin) {
      throw const AuthCancelledException();
    }
    return googleUser!;
  }

  @override
  Future<UserModel?> refreshProfile() async => refreshedUser ?? savedUser;

  @override
  Future<void> logout() async {
    savedUser = null;
  }

  @override
  Future<void> deleteAccount() async {
    deleteCalled = true;
    savedUser = null;
  }
}

void main() {
  testWidgets('LoginScreen muestra solo acceso con Google (sin formulario clásico)',
      (tester) async {
    final fakeRepo = _FakeAuthRepository();

    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          authRepositoryProvider.overrideWithValue(fakeRepo),
        ],
        child: const MaterialApp(home: LoginScreen()),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('CONTINUAR CON GOOGLE'), findsOneWidget);
    expect(find.byType(TextFormField), findsNothing);
    expect(find.text('Solicitar Credencial'), findsNothing);
  });

  test('AuthController inicia sesión, cierra sesión al instante y elimina cuenta',
      () async {
    final fakeRepo = _FakeAuthRepository(
      googleUser: const UserModel(
        id: 7,
        email: 'visitante@gmail.com',
        fullName: 'Visitante Google',
        role: 'turista',
      ),
      refreshedUser: const UserModel(
        id: 7,
        email: 'visitante@gmail.com',
        fullName: 'Visitante Google',
        role: 'guardaparque',
      ),
    );

    final controller = AuthController(fakeRepo);
    await Future<void>.delayed(Duration.zero);

    final ok = await controller.loginWithGoogle();
    expect(ok, isTrue);
    expect(controller.state.user?.role, 'turista');

    final refreshed = await controller.refreshProfile();
    expect(refreshed, isTrue);
    expect(controller.state.user?.role, 'guardaparque');
    expect(controller.state.user?.isRangerOrAdmin, isTrue);

    final deleted = await controller.deleteAccount();
    expect(deleted, isTrue);
    expect(fakeRepo.deleteCalled, isTrue);
    expect(controller.state.user, isNull);
  });

  test('AuthController cancelación de Google no genera error visible', () async {
    final fakeRepo = _FakeAuthRepository()..cancelLogin = true;
    final controller = AuthController(fakeRepo);
    await Future<void>.delayed(Duration.zero);

    final ok = await controller.loginWithGoogle();
    expect(ok, isFalse);
    expect(controller.state.isLoading, isFalse);
    expect(controller.state.error, isNull);
  });

  testWidgets('ProfileScreen muestra botón Eliminar mi cuenta y exige escribir ELIMINAR',
      (tester) async {
    const user = UserModel(
      id: 9,
      email: 'turista@gmail.com',
      fullName: 'Turista Demo',
      role: 'turista',
    );
    final fakeRepo = _FakeAuthRepository(savedUser: user);

    await tester.pumpWidget(
      ProviderScope(
        overrides: [
          authRepositoryProvider.overrideWithValue(fakeRepo),
        ],
        child: const MaterialApp(home: ProfileScreen()),
      ),
    );
    await tester.pumpAndSettle();

    final deleteBtn = find.text('ELIMINAR MI CUENTA');
    await tester.scrollUntilVisible(deleteBtn, 200);
    expect(deleteBtn, findsOneWidget);

    await tester.tap(deleteBtn);
    await tester.pumpAndSettle();

    expect(find.text('ELIMINAR CUENTA PERMANENTEMENTE'), findsOneWidget);

    await tester.enterText(find.byType(TextField), 'ELIMINAR');
    await tester.pump();

    await tester.tap(find.text('ELIMINAR CUENTA'));
    await tester.pumpAndSettle();

    expect(fakeRepo.deleteCalled, isTrue);
  });
}
