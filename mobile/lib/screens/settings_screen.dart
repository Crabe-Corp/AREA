import 'package:flutter/material.dart';

import '../app.dart';
import '../theme/solar_theme.dart';
import '../widgets/solar_choice_chip.dart';
import 'server_config_screen.dart';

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
        Container(
          padding: const EdgeInsets.all(14),
          decoration: BoxDecoration(
            color: cs.surface,
            borderRadius: BorderRadius.circular(14),
            border: Border.all(
              color: cs.outline.withValues(alpha: isDark ? 0.35 : 0.22),
            ),
          ),
          child: Row(
            children: [
              CircleAvatar(
                radius: 22,
                backgroundColor: solar.accentContainer,
                child: Icon(Icons.person_outline_rounded,
                    size: 22, color: solar.accent),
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
                      state.user.isVerified
                          ? '${state.user.email} · ${s.isFr ? 'Vérifié' : 'Verified'}'
                          : state.user.email,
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
        InkWell(
          borderRadius: BorderRadius.circular(14),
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
              borderRadius: BorderRadius.circular(14),
              border: Border.all(
                color: cs.outline.withValues(alpha: isDark ? 0.35 : 0.22),
              ),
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
                        color: solar.accent,
                      ),
                    ),
                  ],
                ),
                const SizedBox(height: 6),
                Text(
                  state.serverUrl,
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
        Container(
          padding: const EdgeInsets.all(14),
          decoration: BoxDecoration(
            color: cs.surface,
            borderRadius: BorderRadius.circular(14),
            border: Border.all(
              color: cs.outline.withValues(alpha: isDark ? 0.35 : 0.22),
            ),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                s.planetThemeTitle,
                style: TextStyle(
                  fontSize: 13,
                  fontWeight: FontWeight.w600,
                  color: cs.onSurface,
                ),
              ),
              const SizedBox(height: 10),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  for (final planet in SolarPalette.values)
                    SolarChoiceChip(
                      avatar: CircleAvatar(
                        backgroundColor: planet.previewSwatch,
                        radius: 7,
                      ),
                      label: planet.label(s.isFr),
                      selected: state.palette == planet,
                      onSelected: () => state.setPalette(planet),
                    ),
                ],
              ),
            ],
          ),
        ),
        const SizedBox(height: 12),
        Container(
          padding: const EdgeInsets.all(14),
          decoration: BoxDecoration(
            color: cs.surface,
            borderRadius: BorderRadius.circular(14),
            border: Border.all(
              color: cs.outline.withValues(alpha: isDark ? 0.35 : 0.22),
            ),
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
                  SolarChoiceChip(
                    label: s.themeSystem,
                    selected: state.themeMode == ThemeMode.system,
                    onSelected: () => state.setThemeMode(ThemeMode.system),
                  ),
                  SolarChoiceChip(
                    label: s.themeLight,
                    selected: state.themeMode == ThemeMode.light,
                    onSelected: () => state.setThemeMode(ThemeMode.light),
                  ),
                  SolarChoiceChip(
                    label: s.themeDark,
                    selected: state.themeMode == ThemeMode.dark,
                    onSelected: () => state.setThemeMode(ThemeMode.dark),
                  ),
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
                  SolarChoiceChip(
                    label: 'Français (FR)',
                    selected: state.locale == 'fr',
                    onSelected: () => state.setLocale('fr'),
                  ),
                  SolarChoiceChip(
                    label: 'English (EN)',
                    selected: state.locale == 'en',
                    onSelected: () => state.setLocale('en'),
                  ),
                ],
              ),
            ],
          ),
        ),
        const SizedBox(height: 16),
        OutlinedButton(
          style: OutlinedButton.styleFrom(
            backgroundColor:
                solar.error.withValues(alpha: isDark ? 0.16 : 0.10),
            foregroundColor: solar.error,
            side: BorderSide(color: solar.error.withValues(alpha: 0.5)),
          ),
          onPressed: state.signOut,
          child: Text(s.logoutButton),
        ),
      ],
    );
  }
}
