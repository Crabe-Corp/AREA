import 'package:flutter/material.dart';

/// Semantic status palette for SOLAR · Orbites (WCAG 2.1 AA >= 6.4:1 contrast).
/// Never uses raw red/green; strictly follows the Figma SOLAR · 01 Orbites charte.
@immutable
class SolarStatusColors extends ThemeExtension<SolarStatusColors> {
  const SolarStatusColors({
    required this.success,
    required this.progress,
    required this.error,
    required this.secondaryText,
    required this.cardBorder,
  });

  final Color success;
  final Color progress;
  final Color error;
  final Color secondaryText;
  final Color cardBorder;

  static const light = SolarStatusColors(
    success: Color(0xFF205C78),
    progress: Color(0xFF795200),
    error: Color(0xFF773D82),
    secondaryText: Color(0xFF4C5B70),
    cardBorder: Color(0xFF6D7B8E),
  );

  static const dark = SolarStatusColors(
    success: Color(0xFF83CAE3),
    progress: Color(0xFFF2CE84),
    error: Color(0xFFE0ADEB),
    secondaryText: Color(0xFFBBC7D9),
    cardBorder: Color(0xFF8798B0),
  );

  @override
  SolarStatusColors copyWith({
    Color? success,
    Color? progress,
    Color? error,
    Color? secondaryText,
    Color? cardBorder,
  }) {
    return SolarStatusColors(
      success: success ?? this.success,
      progress: progress ?? this.progress,
      error: error ?? this.error,
      secondaryText: secondaryText ?? this.secondaryText,
      cardBorder: cardBorder ?? this.cardBorder,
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
    );
  }
}

class SolarTheme {
  SolarTheme._();

  static const double cardRadius = 12;
  static const double navRadius = 18;

  static ThemeData light() {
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
      scaffoldBg: const Color(0xFFF4F7FC),
      statusColors: SolarStatusColors.light,
    );
  }

  static ThemeData dark() {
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
      scaffoldBg: const Color(0xFF101824),
      statusColors: SolarStatusColors.dark,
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
        contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 14),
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
