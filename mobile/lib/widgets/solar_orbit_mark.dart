import 'dart:math' as math;

import 'package:flutter/material.dart';
import 'package:flutter_svg/flutter_svg.dart';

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
        child: SvgPicture.asset(
          'assets/icons/solar_orbit.svg',
          width: size,
          height: size,
          colorFilter: ColorFilter.mode(color, BlendMode.srcIn),
        ),
      ),
    );
  }
}
