import 'dart:math' as math;

import 'package:flutter/material.dart';

/// Monochrome vector SOLAR Orbites emblem (1.8 dp outlined orbit + sun + planet).
class SolarOrbitMark extends StatelessWidget {
  const SolarOrbitMark({
    super.key,
    required this.color,
    this.size = 32,
    this.angleDegrees = 0,
  });

  final Color color;
  final double size;
  final double angleDegrees;

  @override
  Widget build(BuildContext context) {
    final disableMotion = MediaQuery.maybeDisableAnimationsOf(context) ?? false;
    final radians = disableMotion ? 0.0 : angleDegrees * math.pi / 180.0;

    return RepaintBoundary(
      child: Transform.rotate(
        angle: radians,
        child: CustomPaint(
          size: Size.square(size),
          painter: _SolarOrbitPainter(color: color),
        ),
      ),
    );
  }
}

class _SolarOrbitPainter extends CustomPainter {
  const _SolarOrbitPainter({required this.color});

  final Color color;

  @override
  void paint(Canvas canvas, Size size) {
    final cx = size.width / 2;
    final cy = size.height / 2;
    final strokeW = (size.width * 0.056).clamp(1.6, 3.0);

    final strokePaint = Paint()
      ..color = color
      ..style = PaintingStyle.stroke
      ..strokeWidth = strokeW
      ..strokeCap = StrokeCap.round;

    final fillPaint = Paint()
      ..color = color
      ..style = PaintingStyle.fill;

    // Tilted elliptical orbit (-28 deg)
    canvas.save();
    canvas.translate(cx, cy);
    canvas.rotate(-28 * math.pi / 180);
    final orbitRect = Rect.fromCenter(
      center: Offset.zero,
      width: size.width * 0.90,
      height: size.height * 0.48,
    );
    canvas.drawOval(orbitRect, strokePaint);

    // Planet dot on upper-right orbital edge
    canvas.drawCircle(
      Offset(size.width * 0.36, -size.height * 0.14),
      size.width * 0.068,
      fillPaint,
    );
    canvas.restore();

    // Central sun ring
    canvas.drawCircle(Offset(cx, cy), size.width * 0.14, strokePaint);
  }

  @override
  bool shouldRepaint(covariant _SolarOrbitPainter oldDelegate) =>
      oldDelegate.color != color;
}
