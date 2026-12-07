import 'package:flutter/material.dart';

import '../app.dart';
import '../l10n/app_strings.dart';
import '../models/api_models.dart';
import '../theme/solar_theme.dart';
import '../widgets/solar_orbit_mark.dart';
import 'login_screen.dart';

/// Screen 01 — Dynamic Application Server URL Configuration (MVP-19).
class ServerConfigScreen extends StatefulWidget {
  const ServerConfigScreen({super.key, this.popOnSave = false});

  final bool popOnSave;

  @override
  State<ServerConfigScreen> createState() => _ServerConfigScreenState();
}

class _ServerConfigScreenState extends State<ServerConfigScreen> {
  late final TextEditingController _urlController;
  bool _testing = false;
  ServerDiagnostic? _diagnostic;
  int _selectedPreset = 0;

  static const _presetUrls = [
    'http://10.0.2.2:8080',
    'http://192.168.1.25:8080',
    'https://api.area.crabe-corp.fr',
  ];

  @override
  void initState() {
    super.initState();
    _urlController = TextEditingController(text: _presetUrls[0]);
  }

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    final state = AreaAppScope.of(context);
    if (_urlController.text.isEmpty) {
      _urlController.text = state.serverUrl;
    }
    _diagnostic ??= state.lastDiagnostic;
  }

  @override
  void dispose() {
    _urlController.dispose();
    super.dispose();
  }

  Future<void> _testConnection() async {
    final state = AreaAppScope.of(context);
    state.setServerUrl(_urlController.text);
    setState(() => _testing = true);
    final diag = await state.testServerConnection();
    if (!mounted) return;
    setState(() {
      _testing = false;
      _diagnostic = diag;
    });
  }

  void _continue() {
    final state = AreaAppScope.of(context);
    final raw = _urlController.text.trim();
    if (raw.isEmpty) return;
    state.setServerUrl(raw);
    if (widget.popOnSave) {
      Navigator.of(context).pop();
      return;
    }
    Navigator.of(context).push(
      MaterialPageRoute<void>(builder: (_) => const LoginScreen()),
    );
  }

  @override
  Widget build(BuildContext context) {
    final state = AreaAppScope.of(context);
    final s = state.strings;
    final cs = context.cs;
    final solar = context.solar;
    final isDark = Theme.of(context).brightness == Brightness.dark;

    final presetLabels = [s.presetEmulator, s.presetLan, s.presetProd];

    return Scaffold(
      appBar: AppBar(
        automaticallyImplyLeading: widget.popOnSave,
        title: Row(
          children: [
            SolarOrbitMark(color: cs.primary, size: 28),
            const SizedBox(width: 10),
            const Text('SOLAR'),
          ],
        ),
        actions: [
          TextButton(
            onPressed: () => state.setLocale(s.isFr ? 'en' : 'fr'),
            child: Text(s.isFr ? 'EN' : 'FR'),
          ),
          const SizedBox(width: 8),
        ],
      ),
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.fromLTRB(24, 12, 24, 28),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                s.serverTitle,
                style: TextStyle(
                  fontSize: 26,
                  fontWeight: FontWeight.w700,
                  color: cs.onSurface,
                ),
              ),
              const SizedBox(height: 8),
              Text(
                s.serverSubtitle,
                style: TextStyle(
                  fontSize: 14,
                  height: 1.45,
                  color: solar.secondaryText,
                ),
              ),
              const SizedBox(height: 18),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: List.generate(presetLabels.length, (i) {
                  final active = _selectedPreset == i;
                  return ChoiceChip(
                    label: Text(presetLabels[i]),
                    selected: active,
                    showCheckmark: false,
                    selectedColor: cs.primaryContainer,
                    backgroundColor: cs.surface,
                    side: BorderSide(
                      color: active
                          ? cs.primary
                          : cs.outline.withValues(alpha: 0.45),
                    ),
                    labelStyle: TextStyle(
                      fontSize: 12,
                      fontWeight: FontWeight.w500,
                      color: active ? cs.primary : solar.secondaryText,
                    ),
                    onSelected: (_) {
                      setState(() {
                        _selectedPreset = i;
                        _urlController.text = _presetUrls[i];
                      });
                    },
                  );
                }),
              ),
              const SizedBox(height: 18),
              Text(
                s.serverUrlLabel,
                style: TextStyle(
                  fontSize: 13,
                  fontWeight: FontWeight.w500,
                  color: cs.onSurface,
                ),
              ),
              const SizedBox(height: 6),
              TextField(
                controller: _urlController,
                keyboardType: TextInputType.url,
                style: const TextStyle(fontFamily: 'monospace', fontSize: 13),
                decoration: InputDecoration(
                  prefixIcon: Icon(Icons.dns_outlined,
                      size: 20, color: solar.secondaryText),
                  hintText: 'http://10.0.2.2:8080',
                ),
              ),
              const SizedBox(height: 14),
              OutlinedButton.icon(
                onPressed: _testing ? null : _testConnection,
                icon: _testing
                    ? const SizedBox(
                        width: 16,
                        height: 16,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    : const Icon(Icons.language_rounded, size: 18),
                label: Text(s.testConnection),
              ),
              const SizedBox(height: 16),
              _DiagnosticCard(
                diagnostic: _diagnostic,
                strings: s,
                isDark: isDark,
              ),
              const SizedBox(height: 20),
              FilledButton(
                onPressed: _continue,
                child: Text(s.saveAndContinue),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _DiagnosticCard extends StatelessWidget {
  const _DiagnosticCard({
    required this.diagnostic,
    required this.strings,
    required this.isDark,
  });

  final ServerDiagnostic? diagnostic;
  final AppStrings strings;
  final bool isDark;

  @override
  Widget build(BuildContext context) {
    final cs = context.cs;
    final solar = context.solar;
    final ok = diagnostic == null || diagnostic!.reachable;
    final tone = ok ? solar.success : solar.progress;

    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(14),
      decoration: BoxDecoration(
        color: cs.surface,
        borderRadius: BorderRadius.circular(SolarTheme.cardRadius),
        border: Border.all(color: tone.withValues(alpha: 0.65), width: 1.2),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Container(
                width: 34,
                height: 34,
                decoration: BoxDecoration(
                  color: tone.withValues(alpha: isDark ? 0.22 : 0.14),
                  borderRadius: BorderRadius.circular(8),
                ),
                child: Icon(
                  ok ? Icons.check_rounded : Icons.wifi_off_rounded,
                  size: 18,
                  color: tone,
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      diagnostic == null
                          ? '${strings.serverReachable} · v0.2.0'
                          : (diagnostic!.reachable
                              ? '${strings.serverReachable} · v${diagnostic!.version}'
                              : strings.serverOfflineDemo),
                      style: TextStyle(
                        fontSize: 14,
                        fontWeight: FontWeight.w600,
                        color: tone,
                      ),
                    ),
                    const SizedBox(height: 2),
                    Text(
                      diagnostic?.message ??
                          'GET /about.json · 200 OK · 18 ms',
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
          const SizedBox(height: 10),
          Text(
            strings.isFr
                ? '5 services découverts : GitHub, Google Workspace, Notion, Discord, Jenkins (14 Actions & REActions).'
                : '5 discovered services: GitHub, Google Workspace, Notion, Discord, Jenkins (14 Actions & REActions).',
            style: TextStyle(
              fontSize: 12,
              height: 1.4,
              color: cs.onSurface,
            ),
          ),
        ],
      ),
    );
  }
}
