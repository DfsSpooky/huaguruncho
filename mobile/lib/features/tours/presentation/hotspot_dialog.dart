import 'dart:async';

import 'package:audioplayers/audioplayers.dart';
import 'package:flutter/material.dart';

import '../../../core/constants/app_colors.dart';
import '../domain/hotspot_model.dart';

/// Hoja inferior que se abre al tocar un punto dentro del tour 360°.
///
/// Muestra la foto (si la hay), el título, la descripción y una sola acción
/// principal según el tipo. Se cierra deslizando hacia abajo o tocando fuera.
class HotspotSheet extends StatefulWidget {
  final HotspotModel hotspot;

  /// Texto de contexto, p. ej. «Punto de Partida · 4334 m».
  final String? sceneLabel;

  /// Nombre de la parada a la que lleva un punto de navegación.
  final String? targetSceneTitle;
  final VoidCallback? onNavigate;

  const HotspotSheet({
    super.key,
    required this.hotspot,
    this.sceneLabel,
    this.targetSceneTitle,
    this.onNavigate,
  });

  static Future<void> show(
    BuildContext context, {
    required HotspotModel hotspot,
    String? sceneLabel,
    String? targetSceneTitle,
    VoidCallback? onNavigate,
  }) {
    return showModalBottomSheet<void>(
      context: context,
      isScrollControlled: true,
      useRootNavigator: true,
      useSafeArea: true,
      backgroundColor: Colors.transparent,
      barrierColor: Colors.black.withValues(alpha: 0.45),
      builder: (_) => HotspotSheet(
        hotspot: hotspot,
        sceneLabel: sceneLabel,
        targetSceneTitle: targetSceneTitle,
        onNavigate: onNavigate,
      ),
    );
  }

  @override
  State<HotspotSheet> createState() => _HotspotSheetState();
}

class _HotspotKind {
  final String label;
  final IconData icon;
  final Color color;
  const _HotspotKind(this.label, this.icon, this.color);

  static _HotspotKind of(HotspotModel h) {
    if (h.type == 'photo_poi' || (h.hasPhoto && h.type != 'warning')) {
      return const _HotspotKind('Foto', Icons.photo_camera_outlined, AppColors.cordilleraOchre);
    }
    if (h.type == 'audio_guide' || h.hasAudio) {
      return const _HotspotKind('Audio', Icons.headphones_outlined, Color(0xFFB69CF2));
    }
    if (h.type == 'warning') {
      return const _HotspotKind('Aviso', Icons.warning_amber_rounded, AppColors.sunGold);
    }
    if (h.type == 'information') {
      return const _HotspotKind('Info', Icons.info_outline_rounded, Color(0xFF7CC4A0));
    }
    return const _HotspotKind('Ir a parada', Icons.arrow_outward_rounded, Color(0xFF8AB4F8));
  }
}

class _HotspotSheetState extends State<HotspotSheet> {
  AudioPlayer? _player;
  final List<StreamSubscription<dynamic>> _subs = [];
  bool _playing = false;
  Duration _position = Duration.zero;
  Duration _duration = Duration.zero;

  HotspotModel get h => widget.hotspot;
  String get _heroTag => 'hotspot-photo-${h.uuid}';

  @override
  void dispose() {
    for (final s in _subs) {
      s.cancel();
    }
    _player?.dispose();
    super.dispose();
  }

  Future<void> _toggleAudio() async {
    final url = h.audioUrl;
    if (url == null || url.trim().isEmpty) return;

    if (_player == null) {
      final p = AudioPlayer();
      _player = p;
      _subs
        ..add(p.onPositionChanged.listen((d) {
          if (mounted) setState(() => _position = d);
        }))
        ..add(p.onDurationChanged.listen((d) {
          if (mounted) setState(() => _duration = d);
        }))
        ..add(p.onPlayerComplete.listen((_) {
          if (mounted) {
            setState(() {
              _playing = false;
              _position = Duration.zero;
            });
          }
        }));
    }

    if (_playing) {
      await _player!.pause();
      if (mounted) setState(() => _playing = false);
    } else {
      await _player!.play(UrlSource(url));
      if (mounted) setState(() => _playing = true);
    }
  }

  void _openPhoto() {
    HotspotPhotoViewer.open(
      context,
      imageUrl: h.mediaImageUrl!,
      heroTag: _heroTag,
      title: h.title,
      caption: h.content,
    );
  }

  @override
  Widget build(BuildContext context) {
    final kind = _HotspotKind.of(h);
    final hasPhoto = h.hasPhoto;
    final title = h.title.trim().isNotEmpty ? h.title.trim() : kind.label;
    final description = h.content.trim();
    final maxPhotoHeight = MediaQuery.sizeOf(context).height * 0.42;

    final meta = <String>[kind.label];
    if (widget.sceneLabel != null && widget.sceneLabel!.isNotEmpty) meta.add(widget.sceneLabel!);

    return Container(
      decoration: const BoxDecoration(
        color: AppColors.basaltInk,
        borderRadius: BorderRadius.vertical(top: Radius.circular(22)),
      ),
      clipBehavior: Clip.antiAlias,
      child: SingleChildScrollView(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            if (hasPhoto)
              Stack(
                children: [
                  GestureDetector(
                    onTap: _openPhoto,
                    child: ConstrainedBox(
                      constraints: BoxConstraints(maxHeight: maxPhotoHeight),
                      child: AspectRatio(
                        aspectRatio: 4 / 3,
                        child: Hero(
                          tag: _heroTag,
                          child: _NetworkPhoto(url: h.mediaImageUrl!, fit: BoxFit.cover),
                        ),
                      ),
                    ),
                  ),
                  // Sombra suave arriba para que el asa se vea sobre cielos claros.
                  const Positioned(
                    top: 0,
                    left: 0,
                    right: 0,
                    height: 56,
                    child: IgnorePointer(
                      child: DecoratedBox(
                        decoration: BoxDecoration(
                          gradient: LinearGradient(
                            begin: Alignment.topCenter,
                            end: Alignment.bottomCenter,
                            colors: [Color(0x66000000), Colors.transparent],
                          ),
                        ),
                      ),
                    ),
                  ),
                  const Positioned(top: 10, left: 0, right: 0, child: _Handle(light: true)),
                  Positioned(
                    right: 12,
                    bottom: 12,
                    child: _RoundIconButton(
                      icon: Icons.open_in_full_rounded,
                      tooltip: 'Ver foto completa',
                      onTap: _openPhoto,
                    ),
                  ),
                ],
              )
            else
              const Padding(
                padding: EdgeInsets.only(top: 10),
                child: _Handle(light: false),
              ),
            Padding(
              padding: EdgeInsets.fromLTRB(
                22, hasPhoto ? 18 : 14, 22, 20 + MediaQuery.viewPaddingOf(context).bottom),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Row(
                    children: [
                      Icon(kind.icon, size: 15, color: kind.color),
                      const SizedBox(width: 6),
                      Flexible(
                        child: Text(
                          meta.join(' · '),
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(
                            color: Color(0xFF9AA3AC),
                            fontSize: 13,
                            fontWeight: FontWeight.w500,
                          ),
                        ),
                      ),
                    ],
                  ),
                  const SizedBox(height: 6),
                  Text(
                    title,
                    style: const TextStyle(
                      color: Colors.white,
                      fontSize: 22,
                      fontWeight: FontWeight.w700,
                      height: 1.2,
                      letterSpacing: -0.2,
                    ),
                  ),
                  if (description.isNotEmpty) ...[
                    const SizedBox(height: 10),
                    Text(
                      description,
                      style: const TextStyle(
                        color: Color(0xFFCDD3D8),
                        fontSize: 15,
                        height: 1.5,
                      ),
                    ),
                  ],
                  if (h.hasAudio) ...[
                    const SizedBox(height: 18),
                    _AudioBar(
                      playing: _playing,
                      position: _position,
                      duration: _duration,
                      onToggle: _toggleAudio,
                    ),
                  ],
                  if (h.isNavigation && widget.onNavigate != null) ...[
                    const SizedBox(height: 20),
                    _PrimaryButton(
                      icon: Icons.arrow_forward_rounded,
                      label: widget.targetSceneTitle != null
                          ? 'Ir a ${widget.targetSceneTitle}'
                          : 'Ir a esta parada',
                      onTap: () {
                        Navigator.of(context).pop();
                        widget.onNavigate!();
                      },
                    ),
                  ] else if (hasPhoto) ...[
                    const SizedBox(height: 20),
                    _PrimaryButton(
                      icon: Icons.photo_outlined,
                      label: 'Ver foto',
                      onTap: _openPhoto,
                    ),
                  ],
                ],
              ),
            ),
          ],
        ),
      ),
    );
  }
}

// ---------------------------------------------------------------------------
// Visor de foto a pantalla completa
// ---------------------------------------------------------------------------

class HotspotPhotoViewer extends StatefulWidget {
  final String imageUrl;
  final String heroTag;
  final String title;
  final String caption;

  const HotspotPhotoViewer({
    super.key,
    required this.imageUrl,
    required this.heroTag,
    required this.title,
    required this.caption,
  });

  static Future<void> open(
    BuildContext context, {
    required String imageUrl,
    required String heroTag,
    required String title,
    String caption = '',
  }) {
    return Navigator.of(context, rootNavigator: true).push(
      PageRouteBuilder<void>(
        opaque: false,
        barrierColor: Colors.transparent,
        transitionDuration: const Duration(milliseconds: 280),
        reverseTransitionDuration: const Duration(milliseconds: 220),
        pageBuilder: (_, __, ___) => HotspotPhotoViewer(
          imageUrl: imageUrl,
          heroTag: heroTag,
          title: title,
          caption: caption,
        ),
        transitionsBuilder: (_, animation, __, child) =>
            FadeTransition(opacity: animation, child: child),
      ),
    );
  }

  @override
  State<HotspotPhotoViewer> createState() => _HotspotPhotoViewerState();
}

class _HotspotPhotoViewerState extends State<HotspotPhotoViewer>
    with SingleTickerProviderStateMixin {
  // El aviso de zoom solo se muestra la primera vez en la sesión.
  static bool _hintSeen = false;

  final _transform = TransformationController();
  late final AnimationController _zoomAnim;
  Animation<Matrix4>? _zoomTween;
  Offset _doubleTapAt = Offset.zero;

  bool _chromeVisible = true;
  bool _showHint = false;
  Timer? _hintTimer;

  double _dragDy = 0;
  bool _dragging = false;

  bool get _isZoomed => _transform.value.getMaxScaleOnAxis() > 1.01;

  @override
  void initState() {
    super.initState();
    _zoomAnim = AnimationController(vsync: this, duration: const Duration(milliseconds: 220))
      ..addListener(() {
        if (_zoomTween != null) _transform.value = _zoomTween!.value;
      });
    if (!_hintSeen) {
      _hintSeen = true;
      _showHint = true;
      _hintTimer = Timer(const Duration(milliseconds: 2600), () {
        if (mounted) setState(() => _showHint = false);
      });
    }
  }

  @override
  void dispose() {
    _hintTimer?.cancel();
    _zoomAnim.dispose();
    _transform.dispose();
    super.dispose();
  }

  void _onDoubleTap() {
    final Matrix4 end;
    if (_isZoomed) {
      end = Matrix4.identity();
    } else {
      const scale = 2.5;
      final p = _doubleTapAt;
      end = Matrix4.identity()
        ..translateByDouble(-p.dx * (scale - 1), -p.dy * (scale - 1), 0, 1)
        ..scaleByDouble(scale, scale, 1, 1);
    }
    _zoomTween = Matrix4Tween(begin: _transform.value, end: end)
        .animate(CurvedAnimation(parent: _zoomAnim, curve: Curves.easeOutCubic));
    _zoomAnim.forward(from: 0);
    setState(() => _showHint = false);
  }

  // Deslizar hacia abajo (sin zoom) para cerrar.
  void _onInteractionStart(ScaleStartDetails d) {
    _dragging = d.pointerCount == 1 && !_isZoomed;
  }

  void _onInteractionUpdate(ScaleUpdateDetails d) {
    if (!_dragging) return;
    if (d.pointerCount > 1) {
      setState(() {
        _dragging = false;
        _dragDy = 0;
      });
      return;
    }
    setState(() => _dragDy += d.focalPointDelta.dy);
  }

  void _onInteractionEnd(ScaleEndDetails d) {
    if (!_dragging) return;
    _dragging = false;
    final vy = d.velocity.pixelsPerSecond.dy;
    if (_dragDy.abs() > 120 || vy.abs() > 900) {
      Navigator.of(context).pop();
    } else {
      setState(() => _dragDy = 0);
    }
  }

  @override
  Widget build(BuildContext context) {
    final height = MediaQuery.sizeOf(context).height;
    final dragProgress = (_dragDy.abs() / (height * 0.5)).clamp(0.0, 1.0);
    final bgOpacity = 1.0 - dragProgress * 0.7;
    final chromeOn = _chromeVisible && _dragDy == 0;
    final caption = widget.caption.trim();

    return Scaffold(
      backgroundColor: Colors.transparent,
      body: Stack(
        children: [
          Positioned.fill(
            child: ColoredBox(color: Colors.black.withValues(alpha: bgOpacity)),
          ),
          Positioned.fill(
            child: GestureDetector(
              onTap: () => setState(() => _chromeVisible = !_chromeVisible),
              onDoubleTapDown: (d) => _doubleTapAt = d.localPosition,
              onDoubleTap: _onDoubleTap,
              child: AnimatedContainer(
                duration: _dragging ? Duration.zero : const Duration(milliseconds: 200),
                curve: Curves.easeOut,
                transform: Matrix4.translationValues(0, _dragDy, 0),
                child: InteractiveViewer(
                  transformationController: _transform,
                  minScale: 1,
                  maxScale: 5,
                  panEnabled: true,
                  onInteractionStart: _onInteractionStart,
                  onInteractionUpdate: _onInteractionUpdate,
                  onInteractionEnd: _onInteractionEnd,
                  child: Center(
                    child: Hero(
                      tag: widget.heroTag,
                      child: _NetworkPhoto(url: widget.imageUrl, fit: BoxFit.contain),
                    ),
                  ),
                ),
              ),
            ),
          ),

          // Barra superior: solo el botón de cerrar.
          Positioned(
            top: 0,
            left: 0,
            right: 0,
            child: IgnorePointer(
              ignoring: !chromeOn,
              child: AnimatedOpacity(
                opacity: chromeOn ? 1 : 0,
                duration: const Duration(milliseconds: 180),
                child: SafeArea(
                  bottom: false,
                  child: Padding(
                    padding: const EdgeInsets.fromLTRB(12, 8, 12, 0),
                    child: Align(
                      alignment: Alignment.centerLeft,
                      child: _RoundIconButton(
                        icon: Icons.close_rounded,
                        tooltip: 'Cerrar',
                        size: 44,
                        onTap: () => Navigator.of(context).pop(),
                      ),
                    ),
                  ),
                ),
              ),
            ),
          ),

          // Pie con título y descripción.
          Positioned(
            left: 0,
            right: 0,
            bottom: 0,
            child: IgnorePointer(
              ignoring: !chromeOn,
              child: AnimatedOpacity(
                opacity: chromeOn ? 1 : 0,
                duration: const Duration(milliseconds: 180),
                child: Container(
                  decoration: const BoxDecoration(
                    gradient: LinearGradient(
                      begin: Alignment.topCenter,
                      end: Alignment.bottomCenter,
                      colors: [Colors.transparent, Color(0xCC000000)],
                    ),
                  ),
                  padding: const EdgeInsets.fromLTRB(22, 48, 22, 0),
                  child: SafeArea(
                    top: false,
                    minimum: const EdgeInsets.only(bottom: 20),
                    child: Column(
                      mainAxisSize: MainAxisSize.min,
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(
                          widget.title,
                          style: const TextStyle(
                            color: Colors.white,
                            fontSize: 17,
                            fontWeight: FontWeight.w700,
                          ),
                        ),
                        if (caption.isNotEmpty) ...[
                          const SizedBox(height: 4),
                          Text(
                            caption,
                            maxLines: 3,
                            overflow: TextOverflow.ellipsis,
                            style: const TextStyle(
                              color: Color(0xFFD0D4D8),
                              fontSize: 14,
                              height: 1.4,
                            ),
                          ),
                        ],
                      ],
                    ),
                  ),
                ),
              ),
            ),
          ),

          // Aviso de zoom (solo la primera vez).
          Positioned.fill(
            child: IgnorePointer(
              child: Center(
                child: AnimatedOpacity(
                  opacity: _showHint ? 1 : 0,
                  duration: const Duration(milliseconds: 300),
                  child: Container(
                    padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 9),
                    decoration: BoxDecoration(
                      color: Colors.black.withValues(alpha: 0.6),
                      borderRadius: BorderRadius.circular(20),
                    ),
                    child: const Text(
                      'Toca dos veces o pellizca para acercar',
                      style: TextStyle(color: Colors.white, fontSize: 13),
                    ),
                  ),
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}

// ---------------------------------------------------------------------------
// Piezas pequeñas
// ---------------------------------------------------------------------------

class _NetworkPhoto extends StatelessWidget {
  final String url;
  final BoxFit fit;
  const _NetworkPhoto({required this.url, required this.fit});

  @override
  Widget build(BuildContext context) {
    return Image.network(
      url,
      fit: fit,
      width: fit == BoxFit.cover ? double.infinity : null,
      frameBuilder: (context, child, frame, wasSync) {
        if (wasSync) return child;
        return AnimatedOpacity(
          opacity: frame == null ? 0 : 1,
          duration: const Duration(milliseconds: 250),
          child: child,
        );
      },
      loadingBuilder: (context, child, progress) {
        if (progress == null) return child;
        return const ColoredBox(
          color: Color(0xFF1C2024),
          child: Center(
            child: SizedBox(
              width: 22,
              height: 22,
              child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white38),
            ),
          ),
        );
      },
      errorBuilder: (_, __, ___) => const ColoredBox(
        color: Color(0xFF1C2024),
        child: Center(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(Icons.image_not_supported_outlined, color: Colors.white38, size: 28),
              SizedBox(height: 6),
              Text('No se pudo cargar la foto', style: TextStyle(color: Colors.white54, fontSize: 12)),
            ],
          ),
        ),
      ),
    );
  }
}

class _Handle extends StatelessWidget {
  final bool light;
  const _Handle({required this.light});

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Container(
        width: 36,
        height: 4,
        decoration: BoxDecoration(
          color: light ? Colors.white.withValues(alpha: 0.85) : Colors.white24,
          borderRadius: BorderRadius.circular(2),
        ),
      ),
    );
  }
}

class _RoundIconButton extends StatelessWidget {
  final IconData icon;
  final String tooltip;
  final VoidCallback onTap;
  final double size;
  const _RoundIconButton({
    required this.icon,
    required this.tooltip,
    required this.onTap,
    this.size = 36,
  });

  @override
  Widget build(BuildContext context) {
    return Tooltip(
      message: tooltip,
      child: Material(
        color: Colors.black.withValues(alpha: 0.5),
        shape: const CircleBorder(),
        clipBehavior: Clip.antiAlias,
        child: InkWell(
          onTap: onTap,
          child: SizedBox(
            width: size,
            height: size,
            child: Icon(icon, color: Colors.white, size: size * 0.5),
          ),
        ),
      ),
    );
  }
}

class _PrimaryButton extends StatelessWidget {
  final IconData icon;
  final String label;
  final VoidCallback onTap;
  const _PrimaryButton({required this.icon, required this.label, required this.onTap});

  @override
  Widget build(BuildContext context) {
    return SizedBox(
      width: double.infinity,
      height: 50,
      child: FilledButton.icon(
        onPressed: onTap,
        icon: Icon(icon, size: 19),
        label: Text(
          label,
          maxLines: 1,
          overflow: TextOverflow.ellipsis,
          style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w600),
        ),
        style: FilledButton.styleFrom(
          backgroundColor: AppColors.cordilleraOchre,
          foregroundColor: Colors.white,
          shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
        ),
      ),
    );
  }
}

class _AudioBar extends StatelessWidget {
  final bool playing;
  final Duration position;
  final Duration duration;
  final VoidCallback onToggle;
  const _AudioBar({
    required this.playing,
    required this.position,
    required this.duration,
    required this.onToggle,
  });

  String _fmt(Duration d) {
    final m = d.inMinutes;
    final s = d.inSeconds.remainder(60).toString().padLeft(2, '0');
    return '$m:$s';
  }

  @override
  Widget build(BuildContext context) {
    final total = duration.inMilliseconds;
    final progress = total > 0 ? (position.inMilliseconds / total).clamp(0.0, 1.0) : 0.0;

    return Container(
      padding: const EdgeInsets.fromLTRB(8, 8, 16, 8),
      decoration: BoxDecoration(
        color: Colors.white.withValues(alpha: 0.06),
        borderRadius: BorderRadius.circular(14),
      ),
      child: Row(
        children: [
          Material(
            color: Colors.white,
            shape: const CircleBorder(),
            child: InkWell(
              customBorder: const CircleBorder(),
              onTap: onToggle,
              child: SizedBox(
                width: 40,
                height: 40,
                child: Icon(
                  playing ? Icons.pause_rounded : Icons.play_arrow_rounded,
                  color: AppColors.basaltInk,
                  size: 24,
                ),
              ),
            ),
          ),
          const SizedBox(width: 12),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              mainAxisSize: MainAxisSize.min,
              children: [
                Text(
                  playing ? 'Escuchando' : 'Escuchar relato',
                  style: const TextStyle(color: Colors.white, fontSize: 14, fontWeight: FontWeight.w600),
                ),
                const SizedBox(height: 6),
                ClipRRect(
                  borderRadius: BorderRadius.circular(2),
                  child: LinearProgressIndicator(
                    value: progress,
                    minHeight: 3,
                    backgroundColor: Colors.white12,
                    color: Colors.white,
                  ),
                ),
              ],
            ),
          ),
          if (total > 0) ...[
            const SizedBox(width: 12),
            Text(
              playing || position > Duration.zero ? _fmt(position) : _fmt(duration),
              style: const TextStyle(
                color: Color(0xFF9AA3AC),
                fontSize: 12,
                fontFeatures: [FontFeature.tabularFigures()],
              ),
            ),
          ],
        ],
      ),
    );
  }
}
