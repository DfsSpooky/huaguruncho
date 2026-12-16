import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import '../../../core/constants/app_colors.dart';
import '../../../core/localization/app_translations.dart';
import '../../auth/presentation/auth_controller.dart';

class ProfileScreen extends ConsumerStatefulWidget {
  const ProfileScreen({super.key});

  @override
  ConsumerState<ProfileScreen> createState() => _ProfileScreenState();
}

class _ProfileScreenState extends ConsumerState<ProfileScreen> {
  @override
  void initState() {
    super.initState();
    Future.microtask(() {
      if (mounted && ref.read(authControllerProvider).isAuthenticated) {
        ref.read(authControllerProvider.notifier).refreshProfile(silent: true);
      }
    });
  }

  @override
  Widget build(BuildContext context) {
    final authState = ref.watch(authControllerProvider);
    final user = authState.user;
    final isRangerOrAdmin = authState.isAuthenticated && (user?.isRangerOrAdmin ?? false);

    return Scaffold(
      backgroundColor: AppColors.alpineChalk,
      appBar: AppBar(
        backgroundColor: AppColors.pureWhite,
        elevation: 0,
        surfaceTintColor: Colors.transparent,
        shape: const Border(
          bottom: BorderSide(color: AppColors.basaltInk, width: 1.5),
        ),
        title: const Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              'CREDENCIAL DE EXPEDICIONARIO',
              style: TextStyle(
                color: AppColors.basaltInk,
                fontSize: 14.5,
                fontWeight: FontWeight.w900,
                letterSpacing: 0.4,
              ),
            ),
            Text(
              'PERFIL OFICIAL · HUAGURUNCHO 360°',
              style: TextStyle(
                color: AppColors.graniteMuted,
                fontSize: 9,
                fontWeight: FontWeight.w800,
                letterSpacing: 0.6,
              ),
            ),
          ],
        ),
      ),
      body: RefreshIndicator(
        color: AppColors.cordilleraOchre,
        onRefresh: () async {
          if (ref.read(authControllerProvider).isAuthenticated) {
            await ref
                .read(authControllerProvider.notifier)
                .refreshProfile(silent: true);
          }
        },
        child: SingleChildScrollView(
          physics: const AlwaysScrollableScrollPhysics(),
          padding: const EdgeInsets.all(16.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            // 1. Credencial de Expedicionario 2.0
            Container(
              padding: const EdgeInsets.all(18),
              decoration: BoxDecoration(
                color: AppColors.pureWhite,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(color: AppColors.basaltInk, width: 1.5),
                boxShadow: const [
                  BoxShadow(
                    color: AppColors.basaltInk,
                    offset: Offset(2.5, 2.5),
                    blurRadius: 0,
                  ),
                ],
              ),
              child: authState.isAuthenticated && user != null
                  ? Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Container(
                              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                              decoration: BoxDecoration(
                                color: isRangerOrAdmin ? AppColors.yaretaPine : AppColors.cordilleraOchre,
                                borderRadius: BorderRadius.circular(4),
                              ),
                              child: Text(
                                'ROL: ${user.role.toUpperCase()}',
                                style: const TextStyle(
                                  fontSize: 9.5,
                                  fontWeight: FontWeight.w900,
                                  color: Colors.white,
                                  letterSpacing: 0.6,
                                ),
                              ),
                            ),
                            const Text(
                              'ID ACTIVO · HUACHÓN',
                              style: TextStyle(
                                fontSize: 9,
                                fontWeight: FontWeight.w800,
                                color: AppColors.graniteMuted,
                              ),
                            ),
                          ],
                        ),
                        const SizedBox(height: 14),
                        Row(
                          children: [
                            Container(
                              width: 52,
                              height: 52,
                              decoration: BoxDecoration(
                                color: AppColors.basaltInk,
                                borderRadius: BorderRadius.circular(8),
                              ),
                              child: Icon(
                                isRangerOrAdmin ? Icons.verified_user_rounded : Icons.badge_outlined,
                                size: 28,
                                color: isRangerOrAdmin ? const Color(0xFF6EE7B7) : AppColors.cordilleraOchre,
                              ),
                            ),
                            const SizedBox(width: 14),
                            Expanded(
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Text(
                                    user.fullName,
                                    style: const TextStyle(
                                      fontSize: 18,
                                      fontWeight: FontWeight.w900,
                                      color: AppColors.basaltInk,
                                    ),
                                  ),
                                  const SizedBox(height: 2),
                                  Text(
                                    user.email,
                                    style: const TextStyle(
                                      fontSize: 12,
                                      color: AppColors.graniteMuted,
                                      fontWeight: FontWeight.w600,
                                    ),
                                  ),
                                ],
                              ),
                            ),
                          ],
                        ),
                      ],
                    )
                  : Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Container(
                              padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                              decoration: BoxDecoration(
                                color: AppColors.basaltInk,
                                borderRadius: BorderRadius.circular(4),
                              ),
                              child: const Text(
                                'MODALIDAD VISITANTE (OFFLINE)',
                                style: TextStyle(
                                  fontSize: 9.5,
                                  fontWeight: FontWeight.w900,
                                  color: Colors.white,
                                  letterSpacing: 0.5,
                                ),
                              ),
                            ),
                            const Icon(Icons.shield_outlined, size: 16, color: AppColors.cordilleraOchre),
                          ],
                        ),
                        const SizedBox(height: 12),
                        const Text(
                          'Explorador de Montaña',
                          style: TextStyle(
                            fontSize: 18,
                            fontWeight: FontWeight.w900,
                            color: AppColors.basaltInk,
                          ),
                        ),
                        const SizedBox(height: 4),
                        const Text(
                          'Inicia sesión con tu cuenta de Google para guardar tus reportes, sellos de visita y recorridos en Huaguruncho.',
                          style: TextStyle(
                            fontSize: 12,
                            color: AppColors.graniteMuted,
                            height: 1.4,
                          ),
                        ),
                        const SizedBox(height: 16),
                        SizedBox(
                          width: double.infinity,
                          child: ElevatedButton.icon(
                            onPressed: () => context.push('/login'),
                            icon: const Icon(Icons.login_rounded, size: 18),
                            label: const Text('CONTINUAR CON GOOGLE'),
                            style: ElevatedButton.styleFrom(
                              backgroundColor: AppColors.cordilleraOchre,
                              foregroundColor: Colors.white,
                            ),
                          ),
                        ),
                      ],
                    ),
            ),

            const SizedBox(height: 20),

            // 2. Módulos de Configuración e Instrumentos
            const Text(
              '01 // PREFERENCIAS & MEMORIA DE CAMPO',
              style: TextStyle(
                fontSize: 10.5,
                fontWeight: FontWeight.w900,
                color: AppColors.basaltInk,
                letterSpacing: 0.6,
              ),
            ),
            const SizedBox(height: 8),
            Container(
              decoration: BoxDecoration(
                color: AppColors.pureWhite,
                borderRadius: BorderRadius.circular(10),
                border: Border.all(color: AppColors.basaltInk, width: 1.2),
                boxShadow: const [
                  BoxShadow(
                    color: AppColors.basaltInk,
                    offset: Offset(2, 2),
                    blurRadius: 0,
                  ),
                ],
              ),
              child: Material(
                color: Colors.transparent,
                borderRadius: BorderRadius.circular(10),
                clipBehavior: Clip.antiAlias,
                child: Column(
                  children: [
                  ListTile(
                    leading: const Icon(Icons.language_rounded, color: AppColors.cordilleraOchre),
                    title: const Text(
                      'Idioma / Simi / Language',
                      style: TextStyle(fontWeight: FontWeight.w800, fontSize: 13.5),
                    ),
                    subtitle: Text(
                      ref.watch(languageProvider).displayName,
                      style: const TextStyle(fontSize: 11.5, color: AppColors.graniteMuted),
                    ),
                    trailing: const Icon(Icons.chevron_right_rounded, color: AppColors.basaltInk),
                    onTap: () => _showLanguageDialog(context, ref),
                  ),
                  const Divider(height: 1, color: AppColors.glacialBorder),
                  ListTile(
                    leading: const Icon(Icons.download_for_offline_outlined, color: AppColors.yaretaPine),
                    title: const Text(
                      'Gestión de Paquetes Offline',
                      style: TextStyle(fontWeight: FontWeight.w800, fontSize: 13.5),
                    ),
                    subtitle: const Text(
                      'Mapas, rutas y panoramas 360° en almacenamiento local',
                      style: TextStyle(fontSize: 11.5, color: AppColors.graniteMuted),
                    ),
                    trailing: const Icon(Icons.chevron_right_rounded, color: AppColors.basaltInk),
                    onTap: () => context.push('/offline-packages'),
                  ),
                  if (isRangerOrAdmin) ...[
                    const Divider(height: 1, color: AppColors.glacialBorder),
                    ListTile(
                      leading: const Icon(Icons.verified_user_rounded, color: AppColors.yaretaPine),
                      title: const Text(
                        'Puesto de Control Guardaparques (Garita)',
                        style: TextStyle(fontWeight: FontWeight.w800, fontSize: 13.5),
                      ),
                      subtitle: const Text(
                        'Auditoría exclusiva de ingreso y retorno de residuos',
                        style: TextStyle(fontSize: 11.5, color: AppColors.graniteMuted),
                      ),
                      trailing: const Icon(Icons.chevron_right_rounded, color: AppColors.basaltInk),
                      onTap: () => context.push('/ranger-checkpoint'),
                    ),
                  ],
                  const Divider(height: 1, color: AppColors.glacialBorder),
                  ListTile(
                    leading: const Icon(Icons.gavel_rounded, color: AppColors.graniteMuted),
                    title: const Text(
                      'Código de Uso Responsable (No Deje Rastro)',
                      style: TextStyle(fontWeight: FontWeight.w800, fontSize: 13.5),
                    ),
                    trailing: const Icon(Icons.chevron_right_rounded, color: AppColors.basaltInk),
                    onTap: () => context.push('/responsible-use'),
                  ),
                  ],
                ),
              ),
            ),

            if (authState.isAuthenticated) ...[
              const SizedBox(height: 24),
              OutlinedButton.icon(
                onPressed: () {
                  ref.read(authControllerProvider.notifier).logout();
                  ScaffoldMessenger.of(context).showSnackBar(
                    const SnackBar(content: Text('Sesión cerrada correctamente')),
                  );
                },
                icon: const Icon(Icons.logout, color: AppColors.basaltInk),
                label: const Text(
                  'CERRAR SESIÓN ACTIVA',
                  style: TextStyle(
                    color: AppColors.basaltInk,
                    fontWeight: FontWeight.w800,
                  ),
                ),
                style: OutlinedButton.styleFrom(
                  backgroundColor: AppColors.pureWhite,
                  padding: const EdgeInsets.symmetric(vertical: 14),
                  side: const BorderSide(color: AppColors.basaltInk, width: 1.5),
                ),
              ),
              const SizedBox(height: 20),
              Container(
                padding: const EdgeInsets.all(14),
                decoration: BoxDecoration(
                  color: AppColors.pureWhite,
                  borderRadius: BorderRadius.circular(10),
                  border: Border.all(color: AppColors.glacialBorder),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    const Row(
                      children: [
                        Icon(
                          Icons.manage_accounts_outlined,
                          size: 16,
                          color: AppColors.graniteMuted,
                        ),
                        SizedBox(width: 6),
                        Text(
                          'PRIVACIDAD Y CONTROL DE CUENTA',
                          style: TextStyle(
                            fontSize: 10,
                            fontWeight: FontWeight.w900,
                            color: AppColors.graniteMuted,
                            letterSpacing: 0.6,
                          ),
                        ),
                      ],
                    ),
                    const SizedBox(height: 6),
                    const Text(
                      'Puedes eliminar permanentemente tu cuenta y desvincular tus datos personales de Huaguruncho 360° en cualquier momento.',
                      style: TextStyle(
                        fontSize: 11.5,
                        color: AppColors.graniteMuted,
                        height: 1.4,
                      ),
                    ),
                    const SizedBox(height: 10),
                    TextButton.icon(
                      onPressed: () => _showDeleteAccountModal(
                        context,
                        ref,
                        userEmail: user?.email ?? '',
                      ),
                      icon: const Icon(
                        Icons.delete_forever_rounded,
                        size: 18,
                        color: AppColors.error,
                      ),
                      label: const Text(
                        'ELIMINAR MI CUENTA',
                        style: TextStyle(
                          color: AppColors.error,
                          fontWeight: FontWeight.w900,
                          letterSpacing: 0.4,
                        ),
                      ),
                      style: TextButton.styleFrom(
                        backgroundColor: AppColors.crimsonAlertLight,
                        padding: const EdgeInsets.symmetric(vertical: 12),
                        shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(8),
                          side: const BorderSide(color: AppColors.error, width: 1.2),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ],
            const SizedBox(height: 30),
          ],
        ),
        ),
      ),
    );
  }

  void _showLanguageDialog(BuildContext context, WidgetRef ref) {
    final currentLang = ref.read(languageProvider);
    showDialog(
      context: context,
      builder: (ctx) => AlertDialog(
        backgroundColor: AppColors.pureWhite,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(12),
          side: const BorderSide(color: AppColors.basaltInk, width: 1.5),
        ),
        title: const Row(
          children: [
            Icon(Icons.language_rounded, color: AppColors.cordilleraOchre, size: 20),
            SizedBox(width: 8),
            Text('SELECCIONAR IDIOMA', style: TextStyle(fontSize: 14, fontWeight: FontWeight.w900)),
          ],
        ),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          children: AppLanguage.values.map((lang) {
            final isSelected = lang == currentLang;
            return ListTile(
              leading: Text(lang.flagEmoji, style: const TextStyle(fontSize: 22)),
              title: Text(
                lang.displayName,
                style: TextStyle(
                  fontWeight: isSelected ? FontWeight.w900 : FontWeight.w600,
                  color: AppColors.basaltInk,
                ),
              ),
              trailing: isSelected ? const Icon(Icons.check_circle, color: AppColors.cordilleraOchre) : null,
              onTap: () {
                ref.read(languageProvider.notifier).setLanguage(lang);
                Navigator.pop(ctx);
              },
            );
          }).toList(),
        ),
      ),
    );
  }

  void _showDeleteAccountModal(
    BuildContext context,
    WidgetRef ref, {
    required String userEmail,
  }) {
    showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.transparent,
      builder: (_) => _DeleteAccountSheet(
        userEmail: userEmail,
        parentContext: context,
      ),
    );
  }
}

class _DeleteAccountSheet extends ConsumerStatefulWidget {
  final String userEmail;
  final BuildContext parentContext;

  const _DeleteAccountSheet({
    required this.userEmail,
    required this.parentContext,
  });

  @override
  ConsumerState<_DeleteAccountSheet> createState() =>
      _DeleteAccountSheetState();
}

class _DeleteAccountSheetState extends ConsumerState<_DeleteAccountSheet> {
  final _confirmController = TextEditingController();
  String? _localError;
  bool _isSubmitting = false;

  @override
  void dispose() {
    _confirmController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final isConfirmed =
        _confirmController.text.trim().toUpperCase() == 'ELIMINAR';

    return Padding(
      padding: EdgeInsets.only(
        bottom: MediaQuery.of(context).viewInsets.bottom,
      ),
      child: Container(
        decoration: const BoxDecoration(
          color: AppColors.pureWhite,
          borderRadius: BorderRadius.vertical(top: Radius.circular(16)),
          border: Border(
            top: BorderSide(color: AppColors.basaltInk, width: 2),
          ),
        ),
        padding: const EdgeInsets.fromLTRB(20, 14, 20, 28),
        child: SafeArea(
          top: false,
          child: SingleChildScrollView(
            child: Column(
              mainAxisSize: MainAxisSize.min,
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Center(
                  child: Container(
                    width: 38,
                    height: 4,
                    decoration: BoxDecoration(
                      color: AppColors.glacialBorder,
                      borderRadius: BorderRadius.circular(2),
                    ),
                  ),
                ),
                const SizedBox(height: 16),
                Row(
                  children: [
                    Container(
                      padding: const EdgeInsets.all(10),
                      decoration: BoxDecoration(
                        color: AppColors.crimsonAlertLight,
                        borderRadius: BorderRadius.circular(8),
                        border: Border.all(color: AppColors.error, width: 1.4),
                      ),
                      child: const Icon(
                        Icons.delete_forever_rounded,
                        color: AppColors.error,
                        size: 22,
                      ),
                    ),
                    const SizedBox(width: 12),
                    Expanded(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          const Text(
                            'ACCIÓN IRREVERSIBLE',
                            style: TextStyle(
                              fontSize: 9.5,
                              fontWeight: FontWeight.w900,
                              color: AppColors.error,
                              letterSpacing: 0.6,
                            ),
                          ),
                          const SizedBox(height: 2),
                          const Text(
                            'ELIMINAR CUENTA PERMANENTEMENTE',
                            style: TextStyle(
                              fontSize: 14.5,
                              fontWeight: FontWeight.w900,
                              color: AppColors.basaltInk,
                            ),
                          ),
                          if (widget.userEmail.isNotEmpty)
                            Text(
                              widget.userEmail,
                              style: const TextStyle(
                                fontSize: 11.5,
                                color: AppColors.graniteMuted,
                                fontWeight: FontWeight.w600,
                              ),
                            ),
                        ],
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 14),
                Container(
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: AppColors.alpineChalk,
                    borderRadius: BorderRadius.circular(8),
                    border: Border.all(color: AppColors.glacialBorder),
                  ),
                  child: const Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        '• Se eliminará tu perfil, correo, rol y credenciales de acceso.',
                        style: TextStyle(
                          fontSize: 12,
                          color: AppColors.basaltInk,
                          height: 1.45,
                        ),
                      ),
                      SizedBox(height: 4),
                      Text(
                        '• Se desvinculará tu sesión de Google de este dispositivo.',
                        style: TextStyle(
                          fontSize: 12,
                          color: AppColors.basaltInk,
                          height: 1.45,
                        ),
                      ),
                      SizedBox(height: 4),
                      Text(
                        '• Los eco-reportes históricos de conservación permanecerán anonimizados.',
                        style: TextStyle(
                          fontSize: 12,
                          color: AppColors.graniteMuted,
                          height: 1.45,
                        ),
                      ),
                    ],
                  ),
                ),
                const SizedBox(height: 14),
                const Text(
                  'ESCRIBE "ELIMINAR" PARA CONFIRMAR',
                  style: TextStyle(
                    fontSize: 10.5,
                    fontWeight: FontWeight.w900,
                    color: AppColors.basaltInk,
                    letterSpacing: 0.6,
                  ),
                ),
                const SizedBox(height: 6),
                TextField(
                  controller: _confirmController,
                  enabled: !_isSubmitting,
                  textCapitalization: TextCapitalization.characters,
                  onChanged: (_) => setState(() {
                    _localError = null;
                  }),
                  decoration: InputDecoration(
                    hintText: 'ELIMINAR',
                    filled: true,
                    fillColor: AppColors.alpineChalk,
                    contentPadding: const EdgeInsets.symmetric(
                      horizontal: 12,
                      vertical: 12,
                    ),
                    border: OutlineInputBorder(
                      borderRadius: BorderRadius.circular(8),
                      borderSide: const BorderSide(
                        color: AppColors.glacialBorder,
                      ),
                    ),
                    enabledBorder: OutlineInputBorder(
                      borderRadius: BorderRadius.circular(8),
                      borderSide: const BorderSide(
                        color: AppColors.basaltInk,
                        width: 1.2,
                      ),
                    ),
                  ),
                ),
                if (_localError != null) ...[
                  const SizedBox(height: 10),
                  Text(
                    _localError!,
                    style: const TextStyle(
                      color: AppColors.error,
                      fontSize: 12,
                      fontWeight: FontWeight.w700,
                    ),
                  ),
                ],
                const SizedBox(height: 16),
                Row(
                  children: [
                    Expanded(
                      child: OutlinedButton(
                        onPressed: _isSubmitting
                            ? null
                            : () => Navigator.of(context).pop(),
                        style: OutlinedButton.styleFrom(
                          foregroundColor: AppColors.basaltInk,
                          padding: const EdgeInsets.symmetric(vertical: 13),
                          side: const BorderSide(
                            color: AppColors.basaltInk,
                            width: 1.4,
                          ),
                        ),
                        child: const Text(
                          'CANCELAR',
                          style: TextStyle(fontWeight: FontWeight.w800),
                        ),
                      ),
                    ),
                    const SizedBox(width: 10),
                    Expanded(
                      child: ElevatedButton(
                        onPressed: (!isConfirmed || _isSubmitting)
                            ? null
                            : () async {
                                setState(() {
                                  _isSubmitting = true;
                                  _localError = null;
                                });
                                final ok = await ref
                                    .read(authControllerProvider.notifier)
                                    .deleteAccount();
                                if (!context.mounted) return;
                                if (ok) {
                                  Navigator.of(context).pop();
                                  if (widget.parentContext.mounted) {
                                    ScaffoldMessenger.of(widget.parentContext)
                                        .showSnackBar(
                                      const SnackBar(
                                        backgroundColor: AppColors.basaltInk,
                                        content: Text(
                                          'Cuenta eliminada permanentemente.',
                                        ),
                                      ),
                                    );
                                  }
                                } else {
                                  setState(() {
                                    _isSubmitting = false;
                                    _localError = ref
                                            .read(authControllerProvider)
                                            .error ??
                                        'No se pudo eliminar la cuenta. Verifica tu conexión.';
                                  });
                                }
                              },
                        style: ElevatedButton.styleFrom(
                          backgroundColor: AppColors.error,
                          foregroundColor: Colors.white,
                          disabledBackgroundColor: AppColors.glacialBorder,
                          padding: const EdgeInsets.symmetric(vertical: 13),
                        ),
                        child: _isSubmitting
                            ? const SizedBox(
                                width: 18,
                                height: 18,
                                child: CircularProgressIndicator(
                                  strokeWidth: 2,
                                  valueColor: AlwaysStoppedAnimation<Color>(
                                    Colors.white,
                                  ),
                                ),
                              )
                            : const Text(
                                'ELIMINAR CUENTA',
                                style: TextStyle(
                                  fontWeight: FontWeight.w900,
                                ),
                              ),
                      ),
                    ),
                  ],
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
