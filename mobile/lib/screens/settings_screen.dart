import 'package:flutter/material.dart';

import '../app.dart';
import '../theme/solar_theme.dart';
import '../widgets/compact_toggle.dart';
import 'server_config_screen.dart';

/// Screen 12 — Settings, Profile (/auth/me), Server URL, Theme, i18n (FR/EN), WCAG AA & Logout.
class SettingsScreen extends StatelessWidget {
  const SettingsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final state = AreaAppScope.of(context);
    final s = state.strings;
    final cs = context.cs;
    final solar = context.solar;
    final isDark = Theme.of(context).brightness == Brightness.dark;

    return ListView(
      padding: const EdgeInsets.fromLTRB(24, 8, 24, 110),
      children: [
        // User profile card (/api/v1/auth/me)
        Container(
          padding: const EdgeInsets.all(14),
          decoration: BoxDecoration(
            color: cs.surface,
            borderRadius: BorderRadius.circular(SolarTheme.cardRadius),
            border: Border.all(color: cs.outline.withValues(alpha: 0.45)),
          ),
          child: Row(
            children: [
              CircleAvatar(
                radius: 22,
                backgroundColor: cs.primaryContainer,
                child: Icon(Icons.person_outline_rounded,
                    size: 22, color: cs.primary),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      state.user.name,
                      style: TextStyle(
                        fontSize: 15,
                        fontWeight: FontWeight.w700,
                        color: cs.onSurface,
                      ),
                    ),
                    const SizedBox(height: 2),
                    Text(
                      '${state.user.email} · ${state.user.isVerified ? (s.isFr ? 'Vérifié' : 'Verified') : ''}',
                      style: TextStyle(
                        fontSize: 12,
                        color: solar.secondaryText,
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
        const SizedBox(height: 12),

        // Server config card
        InkWell(
          borderRadius: BorderRadius.circular(SolarTheme.cardRadius),
          onTap: () {
            Navigator.of(context).push(
              MaterialPageRoute<void>(
                builder: (_) => const ServerConfigScreen(popOnSave: true),
              ),
            );
          },
          child: Container(
            padding: const EdgeInsets.all(14),
            decoration: BoxDecoration(
              color: cs.surface,
              borderRadius: BorderRadius.circular(SolarTheme.cardRadius),
              border: Border.all(color: cs.outline.withValues(alpha: 0.45)),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  children: [
                    Expanded(
                      child: Text(
                        s.serverTitle,
                        style: TextStyle(
                          fontSize: 13,
                          fontWeight: FontWeight.w500,
                          color: cs.onSurface,
                        ),
                      ),
                    ),
                    Text(
                      '${s.modify} →',
                      style: TextStyle(
                        fontSize: 12,
                        fontWeight: FontWeight.w700,
                        color: cs.primary,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 6),
                Text(
                  '${state.serverUrl}  ·  ✓ v0.2.0',
                  style: TextStyle(
                    fontFamily: 'monospace',
                    fontSize: 12,
                    color: solar.success,
                  ),
                ),
              ],
            ),
          ),
        ),
        const SizedBox(height: 12),

        // Theme & i18n card
        Container(
          padding: const EdgeInsets.all(14),
          decoration: BoxDecoration(
            color: cs.surface,
            borderRadius: BorderRadius.circular(SolarTheme.cardRadius),
            border: Border.all(color: cs.outline.withValues(alpha: 0.45)),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                s.themeTitle,
                style: TextStyle(
                  fontSize: 13,
                  fontWeight: FontWeight.w500,
                  color: cs.onSurface,
                ),
              ),
              const SizedBox(height: 8),
              Wrap(
                spacing: 8,
                children: [
                  _modeChip(context, s.themeSystem, ThemeMode.system, state),
                  _modeChip(context, s.themeLight, ThemeMode.light, state),
                  _modeChip(context, s.themeDark, ThemeMode.dark, state),
                ],
              ),
              const SizedBox(height: 14),
              Text(
                s.langTitle,
                style: TextStyle(
                  fontSize: 13,
                  fontWeight: FontWeight.w500,
                  color: cs.onSurface,
                ),
              ),
              const SizedBox(height: 8),
              Wrap(
                spacing: 8,
                children: [
                  _langChip(context, 'Français (FR)', 'fr', state),
                  _langChip(context, 'English (EN)', 'en', state),
                ],
              ),
            ],
          ),
        ),
        const SizedBox(height: 12),

        // WCAG AA Reduce Motion toggle
        Container(
          padding: const EdgeInsets.fromLTRB(14, 10, 8, 10),
          decoration: BoxDecoration(
            color: cs.surface,
            borderRadius: BorderRadius.circular(SolarTheme.cardRadius),
            border: Border.all(color: cs.outline.withValues(alpha: 0.45)),
          ),
          child: Row(
            children: [
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      s.reduceMotionTitle,
                      style: TextStyle(
                        fontSize: 14,
                        fontWeight: FontWeight.w500,
                        color: cs.onSurface,
                      ),
                    ),
                    const SizedBox(height: 2),
                    Text(
                      s.reduceMotionSubtitle,
                      style: TextStyle(
                        fontSize: 12,
                        color: solar.secondaryText,
                      ),
                    ),
                  ],
                ),
              ),
              CompactToggle(
                value: state.reduceAnimations,
                reduceMotion: state.reduceAnimations,
                semanticLabel: s.reduceMotionTitle,
                onChanged: state.setReduceAnimations,
              ),
            ],
          ),
        ),
        const SizedBox(height: 16),

        // Logout button
        OutlinedButton(
          style: OutlinedButton.styleFrom(
            backgroundColor:
                solar.error.withValues(alpha: isDark ? 0.16 : 0.10),
            foregroundColor: solar.error,
            side: BorderSide(color: solar.error.withValues(alpha: 0.6)),
          ),
          onPressed: state.signOut,
          child: Text(s.logoutButton),
        ),
      ],
    );
  }

  Widget _modeChip(
    BuildContext context,
    String label,
    ThemeMode mode,
    AreaAppState state,
  ) {
    final cs = context.cs;
    final solar = context.solar;
    final selected = state.themeMode == mode;
    return ChoiceChip(
      label: Text(label),
      selected: selected,
      showCheckmark: false,
      selectedColor: cs.primaryContainer,
      backgroundColor: cs.surface,
      side: BorderSide(
        color: selected ? cs.primary : cs.outline.withValues(alpha: 0.45),
      ),
      labelStyle: TextStyle(
        fontSize: 12,
        fontWeight: FontWeight.w500,
        color: selected ? cs.primary : solar.secondaryText,
      ),
      onSelected: (_) => state.setThemeMode(mode),
    );
  }

  Widget _langChip(
    BuildContext context,
    String label,
    String code,
    AreaAppState state,
  ) {
    final cs = context.cs;
    final solar = context.solar;
    final selected = state.locale == code;
    return ChoiceChip(
      label: Text(label),
      selected: selected,
      showCheckmark: false,
      selectedColor: cs.primaryContainer,
      backgroundColor: cs.surface,
      side: BorderSide(
        color: selected ? cs.primary : cs.outline.withValues(alpha: 0.45),
      ),
      labelStyle: TextStyle(
        fontSize: 12,
        fontWeight: FontWeight.w500,
        color: selected ? cs.primary : solar.secondaryText,
      ),
      onSelected: (_) => state.setLocale(code),
    );
  }
}
