import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../app.dart';
import '../theme/solar_theme.dart';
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
                    ChoiceChip(
                      avatar: CircleAvatar(
                        backgroundColor: planet.previewSwatch,
                        radius: 7,
                      ),
                      label: Text(planet.label(s.isFr)),
                      selected: state.palette == planet,
                      showCheckmark: false,
                      selectedColor: solar.accentContainer,
                      backgroundColor: cs.surface,
                      side: BorderSide(
                        color: state.palette == planet
                            ? solar.accent
                            : cs.outline.withValues(alpha: 0.25),
                      ),
                      labelStyle: TextStyle(
                        fontSize: 12,
                        fontWeight: state.palette == planet
                            ? FontWeight.w600
                            : FontWeight.w500,
                        color: state.palette == planet
                            ? solar.accent
                            : solar.secondaryText,
                      ),
                      onSelected: (_) => state.setPalette(planet),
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
        if (!state.isDemoMode && state.apiClient.hasSession) ...[
          const SizedBox(height: 14),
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
                  s.isFr
                      ? 'Données personnelles & RGPD (SEC-GDPR)'
                      : 'Personal Data & GDPR (SEC-GDPR)',
                  style: TextStyle(
                    fontSize: 13,
                    fontWeight: FontWeight.w600,
                    color: cs.onSurface,
                  ),
                ),
                const SizedBox(height: 6),
                Text(
                  s.isFr
                      ? 'Exportez l’inventaire et la copie JSON de vos données (sans secrets) ou supprimez définitivement votre compte.'
                      : 'Export your data inventory and JSON copy (without secrets) or permanently delete your account.',
                  style: TextStyle(
                    fontSize: 12,
                    height: 1.4,
                    color: solar.secondaryText,
                  ),
                ),
                const SizedBox(height: 12),
                SizedBox(
                  width: double.infinity,
                  child: OutlinedButton.icon(
                    onPressed: () => _handleExportGdpr(context, state),
                    icon: const Icon(Icons.download_rounded, size: 18),
                    label: Text(
                      s.isFr
                          ? 'Exporter mes données (JSON)'
                          : 'Export my data (JSON)',
                    ),
                  ),
                ),
                const SizedBox(height: 8),
                SizedBox(
                  width: double.infinity,
                  child: OutlinedButton.icon(
                    style: OutlinedButton.styleFrom(
                      backgroundColor:
                          solar.error.withValues(alpha: isDark ? 0.16 : 0.08),
                      foregroundColor: solar.error,
                      side:
                          BorderSide(color: solar.error.withValues(alpha: 0.5)),
                    ),
                    onPressed: () => _confirmDeleteAccount(context, state),
                    icon: const Icon(Icons.delete_forever_rounded, size: 18),
                    label: Text(
                      s.isFr
                          ? 'Supprimer mon compte (DELETE /me)'
                          : 'Delete my account (DELETE /me)',
                    ),
                  ),
                ),
              ],
            ),
          ),
        ],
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
      selectedColor: solar.accentContainer,
      backgroundColor: cs.surface,
      side: BorderSide(
        color: selected ? solar.accent : cs.outline.withValues(alpha: 0.25),
      ),
      labelStyle: TextStyle(
        fontSize: 12,
        fontWeight: FontWeight.w500,
        color: selected ? solar.accent : solar.secondaryText,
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
      selectedColor: solar.accentContainer,
      backgroundColor: cs.surface,
      side: BorderSide(
        color: selected ? solar.accent : cs.outline.withValues(alpha: 0.25),
      ),
      labelStyle: TextStyle(
        fontSize: 12,
        fontWeight: FontWeight.w500,
        color: selected ? solar.accent : solar.secondaryText,
      ),
      onSelected: (_) => state.setLocale(code),
    );
  }

  Future<void> _handleExportGdpr(
    BuildContext context,
    AreaAppState state,
  ) async {
    final s = state.strings;
    final messenger = ScaffoldMessenger.of(context);
    try {
      final data = await state.exportGdprData();
      if (!context.mounted) return;
      final pretty = const JsonEncoder.withIndent('  ').convert(data);
      await showDialog<void>(
        context: context,
        builder: (ctx) => AlertDialog(
          title: Text(s.isFr ? 'Export RGPD (JSON)' : 'GDPR Export (JSON)'),
          content: SizedBox(
            width: double.maxFinite,
            height: 320,
            child: SingleChildScrollView(
              child: SelectableText(
                pretty,
                style: const TextStyle(fontFamily: 'monospace', fontSize: 11),
              ),
            ),
          ),
          actions: [
            TextButton(
              onPressed: () => Navigator.of(ctx).pop(),
              child: Text(s.isFr ? 'Fermer' : 'Close'),
            ),
            FilledButton.icon(
              onPressed: () async {
                await Clipboard.setData(ClipboardData(text: pretty));
                if (!ctx.mounted) return;
                Navigator.of(ctx).pop();
                messenger.showSnackBar(
                  SnackBar(
                    content: Text(
                      s.isFr
                          ? 'Archive RGPD copiée dans le presse-papiers.'
                          : 'GDPR archive copied to clipboard.',
                    ),
                  ),
                );
              },
              icon: const Icon(Icons.copy_rounded, size: 16),
              label: Text(s.isFr ? 'Copier JSON' : 'Copy JSON'),
            ),
          ],
        ),
      );
    } catch (e) {
      messenger.showSnackBar(SnackBar(content: Text('$e')));
    }
  }

  Future<void> _confirmDeleteAccount(
    BuildContext context,
    AreaAppState state,
  ) async {
    final s = state.strings;
    final messenger = ScaffoldMessenger.of(context);
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: Text(
          s.isFr ? 'Supprimer définitivement ?' : 'Permanently delete?',
        ),
        content: Text(
          s.isFr
              ? 'Votre compte, vos workflows, vos connexions et vos logs seront définitivement supprimés.'
              : 'Your account, workflows, service connections, and logs will be permanently deleted.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(ctx).pop(false),
            child: Text(s.isFr ? 'Annuler' : 'Cancel'),
          ),
          FilledButton(
            onPressed: () => Navigator.of(ctx).pop(true),
            child: Text(s.isFr ? 'Supprimer' : 'Delete'),
          ),
        ],
      ),
    );
    if (confirmed != true) return;
    try {
      await state.deleteMyAccount();
    } catch (e) {
      messenger.showSnackBar(SnackBar(content: Text('$e')));
    }
  }
}
