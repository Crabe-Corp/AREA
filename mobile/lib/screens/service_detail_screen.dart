import 'package:flutter/material.dart';

import '../app.dart';
import '../theme/solar_theme.dart';

class ServiceDetailScreen extends StatelessWidget {
  const ServiceDetailScreen({super.key, required this.serviceId});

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
                      ? '✓ ${svc.authLabel.toUpperCase()} · AES-256-GCM AT REST'
                      : '○ ${svc.authLabel.toUpperCase()}',
                  style: TextStyle(
                    fontFamily: 'monospace',
                    fontSize: 11,
                    fontWeight: FontWeight.w700,
                    color: svc.connected ? solar.success : cs.primary,
                  ),
                ),
                const SizedBox(height: 6),
                Text(
                  '${svc.accountHint} · scopes: ${svc.scopes.join(', ')}',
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
                                  ? 'Connexion OAuth2 non implémentée côté serveur (HTTP 501).'
                                  : 'OAuth2 connection not implemented on server (HTTP 501).',
                            ),
                          ),
                        );
                        return;
                      }
                      if (state.apiClient.hasSession) {
                        try {
                          final url = await state
                              .requestServiceAuthorizationUrl(svc.id);
                          if (url != null && url.isNotEmpty) {
                            messenger.showSnackBar(
                              SnackBar(
                                content: Text(
                                  s.isFr
                                      ? 'OAuth prêt : $url'
                                      : 'OAuth ready: $url',
                                ),
                              ),
                            );
                            return;
                          }
                        } catch (e) {
                          messenger.showSnackBar(
                            SnackBar(content: Text('OAuth error: $e')),
                          );
                          return;
                        }
                      }
                      state.toggleServiceConnection(svc.id, true);
                    },
                    child: Text(s.connectCta),
                  ),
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
