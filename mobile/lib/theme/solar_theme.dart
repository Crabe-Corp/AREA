import 'package:flutter/material.dart';

enum SolarPalette {
  mercury,
  venus,
  earth,
  mars,
  jupiter,
  saturn,
  uranus,
  neptune,
}

extension SolarPaletteInfo on SolarPalette {
  String label(bool isFr) => switch (this) {
        SolarPalette.mercury => isFr ? 'Mercure' : 'Mercury',
        SolarPalette.venus => isFr ? 'Vénus' : 'Venus',
        SolarPalette.earth => isFr ? 'Terre' : 'Earth',
        SolarPalette.mars => 'Mars',
        SolarPalette.jupiter => 'Jupiter',
        SolarPalette.saturn => isFr ? 'Saturne' : 'Saturn',
        SolarPalette.uranus => 'Uranus',
        SolarPalette.neptune => 'Neptune',
      };

  Color get previewSwatch => switch (this) {
        SolarPalette.mercury => const Color(0xFF526078),
        SolarPalette.venus => const Color(0xFFB94B72),
        SolarPalette.earth => const Color(0xFF234B89),
        SolarPalette.mars => const Color(0xFFB33636),
        SolarPalette.jupiter => const Color(0xFF6F4229),
        SolarPalette.saturn => const Color(0xFF1F7A70),
        SolarPalette.uranus => const Color(0xFF176B75),
        SolarPalette.neptune => const Color(0xFF5B4B9E),
      };
}

/// Semantic status + accent palette for SOLAR · Orbites (WCAG 2.1 AA).
@immutable
class SolarStatusColors extends ThemeExtension<SolarStatusColors> {
  const SolarStatusColors({
    required this.success,
    required this.progress,
    required this.error,
    required this.secondaryText,
    required this.cardBorder,
    required this.accent,
    required this.accentContainer,
  });

  final Color success;
  final Color progress;
  final Color error;
  final Color secondaryText;
  final Color cardBorder;
  final Color accent;
  final Color accentContainer;

  static const light = SolarStatusColors(
    success: Color(0xFF205C78),
    progress: Color(0xFFB84A27),
    error: Color(0xFF773D82),
    secondaryText: Color(0xFF4C5B70),
    cardBorder: Color(0xFF6D7B8E),
    accent: Color(0xFFB94B72),
    accentContainer: Color(0xFFFCECF2),
  );

  static const dark = SolarStatusColors(
    success: Color(0xFF83CAE3),
    progress: Color(0xFFF7A98E),
    error: Color(0xFFE0ADEB),
    secondaryText: Color(0xFFBBC7D9),
    cardBorder: Color(0xFF8798B0),
    accent: Color(0xFFF2A7C1),
    accentContainer: Color(0xFF3A222E),
  );

  @override
  SolarStatusColors copyWith({
    Color? success,
    Color? progress,
    Color? error,
    Color? secondaryText,
    Color? cardBorder,
    Color? accent,
    Color? accentContainer,
  }) {
    return SolarStatusColors(
      success: success ?? this.success,
      progress: progress ?? this.progress,
      error: error ?? this.error,
      secondaryText: secondaryText ?? this.secondaryText,
      cardBorder: cardBorder ?? this.cardBorder,
      accent: accent ?? this.accent,
      accentContainer: accentContainer ?? this.accentContainer,
    );
  }

  @override
  SolarStatusColors lerp(ThemeExtension<SolarStatusColors>? other, double t) {
    if (other is! SolarStatusColors) return this;
    return SolarStatusColors(
      success: Color.lerp(success, other.success, t) ?? success,
      progress: Color.lerp(progress, other.progress, t) ?? progress,
      error: Color.lerp(error, other.error, t) ?? error,
      secondaryText:
          Color.lerp(secondaryText, other.secondaryText, t) ?? secondaryText,
      cardBorder: Color.lerp(cardBorder, other.cardBorder, t) ?? cardBorder,
      accent: Color.lerp(accent, other.accent, t) ?? accent,
      accentContainer: Color.lerp(accentContainer, other.accentContainer, t) ??
          accentContainer,
    );
  }
}

class SolarTheme {
  SolarTheme._();

  static const double cardRadius = 12;
  static const double navRadius = 18;

  static ThemeData light([SolarPalette palette = SolarPalette.venus]) {
    final (bg, accent, accentBg) = switch (palette) {
      SolarPalette.mercury => (
          const Color(0xFFF5F6F9),
          const Color(0xFF526078),
          const Color(0xFFECEFF5),
        ),
      SolarPalette.venus => (
          const Color(0xFFF7F6FA),
          const Color(0xFFB94B72),
          const Color(0xFFFCECF2),
        ),
      SolarPalette.earth => (
          const Color(0xFFF4F7FC),
          const Color(0xFF234B89),
          const Color(0xFFE3ECFA),
        ),
      SolarPalette.mars => (
          const Color(0xFFFAF5F5),
          const Color(0xFFB33636),
          const Color(0xFFFCE9E9),
        ),
      SolarPalette.jupiter => (
          const Color(0xFFF8F5F2),
          const Color(0xFF6F4229),
          const Color(0xFFF5EBE4),
        ),
      SolarPalette.saturn => (
          const Color(0xFFF4F9F8),
          const Color(0xFF1F7A70),
          const Color(0xFFE4F5F2),
        ),
      SolarPalette.uranus => (
          const Color(0xFFF3F8F9),
          const Color(0xFF176B75),
          const Color(0xFFE2F4F6),
        ),
      SolarPalette.neptune => (
          const Color(0xFFF6F5FA),
          const Color(0xFF5B4B9E),
          const Color(0xFFEEEBFB),
        ),
    };
    const scheme = ColorScheme(
      brightness: Brightness.light,
      primary: Color(0xFF234B89),
      onPrimary: Color(0xFFFFFFFF),
      primaryContainer: Color(0xFFE3ECFA),
      onPrimaryContainer: Color(0xFF234B89),
      secondary: Color(0xFF205C78),
      onSecondary: Color(0xFFFFFFFF),
      secondaryContainer: Color(0xFFDCEEF5),
      onSecondaryContainer: Color(0xFF172338),
      error: Color(0xFF773D82),
      onError: Color(0xFFFFFFFF),
      surface: Color(0xFFFFFFFF),
      onSurface: Color(0xFF172338),
      onSurfaceVariant: Color(0xFF4C5B70),
      outline: Color(0xFF6D7B8E),
      outlineVariant: Color(0xFFD5DEE9),
      shadow: Color(0x1C172338),
      scrim: Color(0x66101824),
      inverseSurface: Color(0xFF1B2738),
      onInverseSurface: Color(0xFFEDF3FC),
      inversePrimary: Color(0xFFA8C8FF),
    );
    return _buildTheme(
      scheme: scheme,
      scaffoldBg: bg,
      statusColors: SolarStatusColors.light.copyWith(
        accent: accent,
        accentContainer: accentBg,
      ),
    );
  }

  static ThemeData dark([SolarPalette palette = SolarPalette.venus]) {
    final (bg, accent, accentBg) = switch (palette) {
      SolarPalette.mercury => (
          const Color(0xFF12151C),
          const Color(0xFFB8C5DB),
          const Color(0xFF242B38),
        ),
      SolarPalette.venus => (
          const Color(0xFF13141E),
          const Color(0xFFF2A7C1),
          const Color(0xFF3A222E),
        ),
      SolarPalette.earth => (
          const Color(0xFF101824),
          const Color(0xFFA8C8FF),
          const Color(0xFF273C59),
        ),
      SolarPalette.mars => (
          const Color(0xFF181213),
          const Color(0xFFF49B9B),
          const Color(0xFF3C2022),
        ),
      SolarPalette.jupiter => (
          const Color(0xFF161210),
          const Color(0xFFD9A78C),
          const Color(0xFF332118),
        ),
      SolarPalette.saturn => (
          const Color(0xFF101817),
          const Color(0xFF7FE3D9),
          const Color(0xFF1B3633),
        ),
      SolarPalette.uranus => (
          const Color(0xFF10171A),
          const Color(0xFF83D6DF),
          const Color(0xFF1B3438),
        ),
      SolarPalette.neptune => (
          const Color(0xFF13121E),
          const Color(0xFFC2B5F7),
          const Color(0xFF2A2442),
        ),
    };
    const scheme = ColorScheme(
      brightness: Brightness.dark,
      primary: Color(0xFFA8C8FF),
      onPrimary: Color(0xFF101824),
      primaryContainer: Color(0xFF273C59),
      onPrimaryContainer: Color(0xFFA8C8FF),
      secondary: Color(0xFF83CAE3),
      onSecondary: Color(0xFF101824),
      secondaryContainer: Color(0xFF1C3545),
      onSecondaryContainer: Color(0xFFEDF3FC),
      error: Color(0xFFE0ADEB),
      onError: Color(0xFF101824),
      surface: Color(0xFF1B2738),
      onSurface: Color(0xFFEDF3FC),
      onSurfaceVariant: Color(0xFFBBC7D9),
      outline: Color(0xFF8798B0),
      outlineVariant: Color(0xFF2E3D52),
      shadow: Color(0x6B050A14),
      scrim: Color(0x99000000),
      inverseSurface: Color(0xFFEDF3FC),
      onInverseSurface: Color(0xFF172338),
      inversePrimary: Color(0xFF234B89),
    );
    return _buildTheme(
      scheme: scheme,
      scaffoldBg: bg,
      statusColors: SolarStatusColors.dark.copyWith(
        accent: accent,
        accentContainer: accentBg,
      ),
    );
  }

  static ThemeData _buildTheme({
    required ColorScheme scheme,
    required Color scaffoldBg,
    required SolarStatusColors statusColors,
  }) {
    return ThemeData(
      useMaterial3: true,
      fontFamily: 'Roboto',
      colorScheme: scheme,
      scaffoldBackgroundColor: scaffoldBg,
      extensions: [statusColors],
      appBarTheme: AppBarTheme(
        backgroundColor: scaffoldBg,
        foregroundColor: scheme.onSurface,
        elevation: 0,
        scrolledUnderElevation: 0,
        titleTextStyle: TextStyle(
          fontFamily: 'Roboto',
          fontSize: 21,
          fontWeight: FontWeight.w500,
          color: scheme.onSurface,
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: scheme.surface,
        contentPadding:
            const EdgeInsets.symmetric(horizontal: 14, vertical: 14),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(cardRadius),
          borderSide: BorderSide(color: scheme.outline.withValues(alpha: 0.55)),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(cardRadius),
          borderSide: BorderSide(color: scheme.outline.withValues(alpha: 0.55)),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(cardRadius),
          borderSide: BorderSide(color: scheme.primary, width: 1.6),
        ),
        errorBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(cardRadius),
          borderSide: BorderSide(color: scheme.error, width: 1.5),
        ),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          minimumSize: const Size.fromHeight(50),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(cardRadius),
          ),
          textStyle: const TextStyle(
            fontFamily: 'Roboto',
            fontSize: 15,
            fontWeight: FontWeight.w500,
          ),
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          minimumSize: const Size.fromHeight(48),
          backgroundColor: scheme.surface,
          foregroundColor: scheme.onSurface,
          side: BorderSide(color: scheme.outline.withValues(alpha: 0.55)),
          shape: RoundedRectangleBorder(
            borderRadius: BorderRadius.circular(cardRadius),
          ),
          textStyle: const TextStyle(
            fontFamily: 'Roboto',
            fontSize: 14,
            fontWeight: FontWeight.w500,
          ),
        ),
      ),
    );
  }
}

extension SolarThemeContext on BuildContext {
  ColorScheme get cs => Theme.of(this).colorScheme;
  SolarStatusColors get solar =>
      Theme.of(this).extension<SolarStatusColors>() ?? SolarStatusColors.light;
}
