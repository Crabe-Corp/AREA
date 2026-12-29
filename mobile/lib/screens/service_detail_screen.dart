import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../app.dart';
import '../theme/solar_theme.dart';
import '../widgets/service_config_sheets.dart';

class ServiceDetailScreen extends StatelessWidget {
  const ServiceDetailScreen({super.key, required this.serviceId});

  static const _browserChannel = MethodChannel('area/browser');

  final String serviceId;

  @override
  Widget build(BuildContext context) {
    final state = AreaAppScope.of(context);
    final s = state.strings;
    final cs = context.cs;
    final solar = context.solar;
    final isDark = Theme.of(context).brightness == Brightness.dark;

    final svc = state.services.firstWhere(
      (item) => item.id == serviceId,
      orElse: () => state.services.first,
    );

    return Scaffold(
      appBar: AppBar(title: Text(svc.displayName)),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(24, 8, 24, 32),
        children: [
          Container(
            padding: const EdgeInsets.all(14),
            decoration: BoxDecoration(
              color: cs.surface,
              borderRadius: BorderRadius.circular(SolarTheme.cardRadius),
              border: Border.all(
                color: (svc.connected ? solar.success : cs.primary)
                    .withValues(alpha: 0.65),
                width: 1.2,
              ),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  svc.connected
                      ? (s.isFr ? '✓ CONNECTÉ' : '✓ CONNECTED')
                      : (s.isFr ? '○ NON CONNECTÉ' : '○ NOT CONNECTED'),
                  style: TextStyle(
                    fontFamily: 'monospace',
                    fontSize: 11,
                    fontWeight: FontWeight.w700,
                    color: svc.connected ? solar.success : cs.primary,
                  ),
                ),
                const SizedBox(height: 6),
                Text(
                  svc.scopes.isEmpty
                      ? svc.accountHint
                      : '${svc.accountHint} · ${svc.scopes.join(', ')}',
                  style: TextStyle(
                    fontSize: 13,
                    fontWeight: FontWeight.w500,
                    color: cs.onSurface,
                  ),
                ),
                const SizedBox(height: 4),
                Text(
                  svc.expiresLabel,
                  style: TextStyle(fontSize: 12, color: solar.secondaryText),
                ),
                const SizedBox(height: 12),
                if (svc.connected)
                  SizedBox(
                    width: double.infinity,
                    child: OutlinedButton(
                      style: OutlinedButton.styleFrom(
                        backgroundColor:
                            solar.error.withValues(alpha: isDark ? 0.18 : 0.10),
                        foregroundColor: solar.error,
                        side: BorderSide(
                            color: solar.error.withValues(alpha: 0.65)),
                      ),
                      onPressed: () =>
                          state.toggleServiceConnection(svc.id, false),
                      child: Text(s.revokeDisconnect),
                    ),
                  )
                else
                  FilledButton(
                    onPressed: () async {
                      final messenger = ScaffoldMessenger.of(context);
                      if (!state.isDemoMode && state.servicesNotImplemented) {
                        messenger.showSnackBar(
                          SnackBar(
                            content: Text(
                              s.isFr
                                  ? 'La connexion à ce service n’est pas disponible pour le moment.'
                                  : 'Connecting to this service is not available right now.',
                            ),
                          ),
                        );
                        return;
                      }
                      if (state.apiClient.hasSession) {
                        if (svc.authLabel.toUpperCase() == 'API_KEY') {
                          await showApiCredentialsSheet(
                            context,
                            serviceId: svc.id,
                            displayName: svc.displayName,
                          );
                          return;
                        }
                        try {
                          final info =
                              await state.requestServiceAuthorization(svc.id);
                          if (info != null &&
                              info.authorizationUrl.isNotEmpty) {
                            try {
                              await _browserChannel.invokeMethod<void>(
                                'openUrl',
                                {'url': info.authorizationUrl},
                              );
                            } catch (_) {}
                            if (!context.mounted) return;
                            await showDialog<void>(
                              context: context,
                              builder: (_) => _ServiceOAuthCallbackDialog(
                                serviceId: svc.id,
                                displayName: svc.displayName,
                                expectedState: info.state,
                                isFr: s.isFr,
                                onComplete: (code, cbState) async {
                                  await state.completeServiceOAuthCallback(
                                    serviceId: svc.id,
                                    code: code,
                                    state: cbState,
                                  );
                                },
                              ),
                            );
                            return;
                          }
                        } catch (e) {
                          messenger.showSnackBar(
                            SnackBar(content: Text('$e')),
                          );
                          return;
                        }
                      }
                      state.toggleServiceConnection(svc.id, true);
                    },
                    child: Text(s.connectCta),
                  ),
                if (!state.isDemoMode && state.apiClient.hasSession) ...[
                  const SizedBox(height: 10),
                  if (svc.authLabel.toUpperCase() == 'OAUTH2')
                    SizedBox(
                      width: double.infinity,
                      child: OutlinedButton.icon(
                        onPressed: () => showOAuthConfigSheet(
                          context,
                          serviceId: svc.id,
                          displayName: svc.displayName,
                        ),
                        icon: const Icon(Icons.tune_rounded, size: 18),
                        label: Text(
                          s.isFr ? 'Configurer OAuth2' : 'Configure OAuth2',
                        ),
                      ),
                    )
                  else if (svc.authLabel.toUpperCase() == 'API_KEY')
                    SizedBox(
                      width: double.infinity,
                      child: OutlinedButton.icon(
                        onPressed: () => showApiCredentialsSheet(
                          context,
                          serviceId: svc.id,
                          displayName: svc.displayName,
                        ),
                        icon: const Icon(Icons.key_rounded, size: 18),
                        label: Text(s.isFr ? 'Clés API' : 'API keys'),
                      ),
                    ),
                ],
              ],
            ),
          ),
          const SizedBox(height: 18),
          Text(
            s.discoveredCapabilities,
            style: TextStyle(
              fontSize: 15,
              fontWeight: FontWeight.w500,
              color: cs.onSurface,
            ),
          ),
          const SizedBox(height: 10),
          for (final cap in svc.capabilities) ...[
            Container(
              padding: const EdgeInsets.all(12),
              decoration: BoxDecoration(
                color: cs.surface,
                borderRadius: BorderRadius.circular(SolarTheme.cardRadius),
                border: Border.all(color: cs.outline.withValues(alpha: 0.45)),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    '${cap.kind} · ${cap.name}',
                    style: TextStyle(
                      fontFamily: 'monospace',
                      fontSize: 12,
                      fontWeight: FontWeight.w700,
                      color: cap.kind == 'ACTION' ? cs.primary : solar.success,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    cap.description,
                    style: TextStyle(
                      fontSize: 12,
                      height: 1.4,
                      color: cs.onSurface,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    cap.keysSummary,
                    style: TextStyle(
                      fontFamily: 'monospace',
                      fontSize: 11,
                      color: solar.secondaryText,
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 8),
          ],
        ],
      ),
    );
  }
}

class _ServiceOAuthCallbackDialog extends StatefulWidget {
  const _ServiceOAuthCallbackDialog({
    required this.serviceId,
    required this.displayName,
    required this.expectedState,
    required this.isFr,
    required this.onComplete,
  });

  final String serviceId;
  final String displayName;
  final String expectedState;
  final bool isFr;
  final Future<void> Function(String code, String state) onComplete;

  @override
  State<_ServiceOAuthCallbackDialog> createState() =>
      _ServiceOAuthCallbackDialogState();
}

class _ServiceOAuthCallbackDialogState
    extends State<_ServiceOAuthCallbackDialog> {
  final _ctrl = TextEditingController();
  bool _submitting = false;
  String? _error;

  @override
  void dispose() {
    _ctrl.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    final raw = _ctrl.text.trim();
    if (raw.isEmpty) {
      setState(() {
        _error = widget.isFr
            ? 'Collez l’URL de redirection (ou le code OAuth2).'
            : 'Paste the redirect URL (or OAuth2 code).';
      });
      return;
    }

    String code = raw;
    String cbState = widget.expectedState;
    if (raw.contains('code=')) {
      final uri = Uri.tryParse(raw);
      if (uri != null) {
        code = uri.queryParameters['code'] ?? code;
        cbState = uri.queryParameters['state'] ?? cbState;
      }
    }

    setState(() {
      _submitting = true;
      _error = null;
    });

    try {
      await widget.onComplete(code, cbState);
      if (!mounted) return;
      Navigator.of(context).pop();
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            widget.isFr
                ? '${widget.displayName} connecté !'
                : '${widget.displayName} connected!',
          ),
        ),
      );
    } catch (e) {
      if (!mounted) return;
      setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _submitting = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: Text(
        widget.isFr
            ? 'Connexion ${widget.displayName}'
            : 'Connect ${widget.displayName}',
      ),
      content: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            widget.isFr
                ? 'Autorisez l’accès dans votre navigateur, puis collez l’URL de redirection ici.'
                : 'Authorize access in your browser, then paste the redirect URL here.',
            style: const TextStyle(fontSize: 13),
          ),
          const SizedBox(height: 12),
          TextField(
            controller: _ctrl,
            decoration: InputDecoration(
              labelText: widget.isFr
                  ? 'URL de redirection ou code'
                  : 'Redirect URL or code',
              errorText: _error,
            ),
          ),
        ],
      ),
      actions: [
        TextButton(
          onPressed: _submitting ? null : () => Navigator.of(context).pop(),
          child: Text(widget.isFr ? 'Annuler' : 'Cancel'),
        ),
        FilledButton(
          onPressed: _submitting ? null : _submit,
          child: Text(widget.isFr ? 'Valider' : 'Confirm'),
        ),
      ],
    );
  }
}
