import 'package:flutter/material.dart';

import '../app.dart';
import '../theme/solar_theme.dart';
import '../widgets/service_config_sheets.dart';
import 'service_detail_screen.dart';

class ServicesScreen extends StatelessWidget {
  const ServicesScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final state = AreaAppScope.of(context);
    final s = state.strings;
    final cs = context.cs;
    final solar = context.solar;
    final isDark = Theme.of(context).brightness == Brightness.dark;

    if (state.services.isEmpty) {
      return ListView(
        padding: const EdgeInsets.fromLTRB(24, 24, 24, 110),
        children: [
          if (state.servicesNotImplemented)
            Container(
              padding: const EdgeInsets.all(20),
              decoration: BoxDecoration(
                color: cs.surface,
                borderRadius: BorderRadius.circular(SolarTheme.cardRadius),
                border: Border.all(
                  color: solar.progress.withValues(alpha: 0.45),
                ),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Icon(Icons.construction_rounded,
                      size: 28, color: solar.progress),
                  const SizedBox(height: 12),
                  Text(
                    s.isFr
                        ? 'Services non implémentés côté serveur'
                        : 'Services not implemented on server',
                    style: TextStyle(
                      fontSize: 16,
                      fontWeight: FontWeight.w700,
                      color: cs.onSurface,
                    ),
                  ),
                  const SizedBox(height: 6),
                  Text(
                    s.isFr
                        ? 'L’endpoint /api/v1/services renvoie HTTP 501 (en cours côté backend). Activez le mode démo si vous souhaitez prévisualiser le catalogue.'
                        : 'The /api/v1/services endpoint returns HTTP 501 (pending on backend). Switch to demo mode to preview the catalog.',
                    style: TextStyle(
                      fontSize: 13,
                      height: 1.45,
                      color: solar.secondaryText,
                    ),
                  ),
                  const SizedBox(height: 14),
                  OutlinedButton.icon(
                    onPressed: state.enableDemoMode,
                    icon: Icon(Icons.science_outlined,
                        size: 18, color: solar.accent),
                    label: Text(
                      s.isFr ? 'Passer en mode démo' : 'Switch to demo mode',
                    ),
                  ),
                ],
              ),
            )
          else
            Text(
              s.isFr
                  ? 'Aucun service disponible pour le moment.'
                  : 'No services available yet.',
              style: TextStyle(fontSize: 14, color: solar.secondaryText),
            ),
        ],
      );
    }

    return RefreshIndicator(
      onRefresh: state.syncWithBackend,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(24, 8, 24, 110),
        children: [
          if (state.servicesNotImplemented) ...[
            Container(
              padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
              decoration: BoxDecoration(
                color: cs.surface,
                borderRadius: BorderRadius.circular(12),
                border: Border.all(
                  color: solar.progress.withValues(alpha: 0.45),
                ),
              ),
              child: Row(
                children: [
                  Icon(Icons.info_outline_rounded,
                      size: 18, color: solar.progress),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Text(
                      s.isFr
                          ? 'Catalogue réel (/about.json) · Connexion OAuth2 non implémentée (HTTP 501)'
                          : 'Live catalog (/about.json) · OAuth2 connect not implemented (HTTP 501)',
                      style: TextStyle(
                        fontSize: 12,
                        color: solar.secondaryText,
                      ),
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 12),
          ],
          Text(
            '${s.servicesDiscoveryNote} · ${state.connectedServicesCount}/${state.services.length}',
            style: TextStyle(
              fontSize: 13,
              height: 1.4,
              color: solar.secondaryText,
            ),
          ),
          if (!state.isDemoMode && state.apiClient.hasSession) ...[
            const SizedBox(height: 12),
            FilledButton.tonalIcon(
              onPressed: () => showOAuthConfigSheet(context),
              icon: const Icon(Icons.add_rounded, size: 18),
              label: Text(
                s.isFr ? 'Ajouter un service OAuth2' : 'Add OAuth2 service',
              ),
            ),
          ],
          const SizedBox(height: 14),
          for (final svc in state.services) ...[
            Material(
              color: cs.surface,
              borderRadius: BorderRadius.circular(SolarTheme.cardRadius),
              child: InkWell(
                borderRadius: BorderRadius.circular(SolarTheme.cardRadius),
                onTap: () {
                  Navigator.of(context).push(
                    MaterialPageRoute<void>(
                      builder: (_) => ServiceDetailScreen(serviceId: svc.id),
                    ),
                  );
                },
                child: Container(
                  padding: const EdgeInsets.all(14),
                  decoration: BoxDecoration(
                    borderRadius: BorderRadius.circular(14),
                    border: Border.all(
                      color: svc.connected
                          ? cs.outline.withValues(alpha: isDark ? 0.35 : 0.22)
                          : solar.accent.withValues(alpha: 0.65),
                    ),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          Expanded(
                            child: Text(
                              svc.displayName,
                              style: TextStyle(
                                fontSize: 15,
                                fontWeight: FontWeight.w700,
                                color: cs.onSurface,
                              ),
                            ),
                          ),
                          Container(
                            padding: const EdgeInsets.symmetric(
                                horizontal: 10, vertical: 5),
                            decoration: BoxDecoration(
                              color: svc.connected
                                  ? solar.success
                                      .withValues(alpha: isDark ? 0.22 : 0.14)
                                  : solar.accentContainer,
                              borderRadius: BorderRadius.circular(8),
                            ),
                            child: Text(
                              svc.connected ? s.connected : s.connectCta,
                              style: TextStyle(
                                fontSize: 11,
                                fontWeight: FontWeight.w600,
                                color: svc.connected
                                    ? solar.success
                                    : solar.accent,
                              ),
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 6),
                      Text(
                        '${svc.authLabel}  ·  ${svc.actionsCount} Actions · ${svc.reactionsCount} REActions',
                        style: TextStyle(
                          fontSize: 12,
                          color: solar.secondaryText,
                        ),
                      ),
                    ],
                  ),
                ),
              ),
            ),
            const SizedBox(height: 10),
          ],
        ],
      ),
    );
  }
}
