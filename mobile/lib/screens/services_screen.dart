import 'package:flutter/material.dart';

import '../app.dart';
import '../theme/solar_theme.dart';
import 'service_detail_screen.dart';

/// Screen 09 — Dynamic Services & OAuth2 Catalog (/about.json + /api/v1/services).
class ServicesScreen extends StatelessWidget {
  const ServicesScreen({super.key});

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
        Text(
          '${s.servicesDiscoveryNote} · ${state.connectedServicesCount}/${state.services.length}',
          style: TextStyle(
            fontSize: 13,
            height: 1.4,
            color: solar.secondaryText,
          ),
        ),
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
                              color:
                                  svc.connected ? solar.success : solar.accent,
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
    );
  }
}
