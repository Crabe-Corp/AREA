import 'package:flutter/material.dart';

import '../app.dart';
import '../models/api_models.dart';
import '../theme/solar_theme.dart';

/// Screen 07 — Execution Log Trace (trigger_payload JSONB + step_results + sanitized error_message).
class ExecutionLogScreen extends StatelessWidget {
  const ExecutionLogScreen({super.key, required this.entry});

  final ExecutionLogEntry entry;

  @override
  Widget build(BuildContext context) {
    final state = AreaAppScope.of(context);
    final s = state.strings;
    final cs = context.cs;
    final solar = context.solar;
    final isDark = Theme.of(context).brightness == Brightness.dark;

    final (bannerTone, bannerTag) = switch (entry.status) {
      RunStatus.ok => (solar.success, s.succeededLabel.toUpperCase()),
      RunStatus.running => (solar.progress, s.runningLabel.toUpperCase()),
      RunStatus.error => (solar.error, s.failedLabel.toUpperCase()),
    };

    return Scaffold(
      appBar: AppBar(
        title: Text(s.isFr ? 'Exécution #${entry.id}' : 'Run #${entry.id}'),
        actions: [
          Center(
            child: Padding(
              padding: const EdgeInsets.only(right: 20),
              child: Text(
                '${entry.durationMs} ms',
                style: TextStyle(
                  fontFamily: 'monospace',
                  fontSize: 13,
                  fontWeight: FontWeight.w600,
                  color: cs.primary,
                ),
              ),
            ),
          ),
        ],
      ),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(24, 8, 24, 32),
        children: [
          Container(
            padding: const EdgeInsets.all(14),
            decoration: BoxDecoration(
              color: cs.surface,
              borderRadius: BorderRadius.circular(SolarTheme.cardRadius),
              border: Border.all(
                color: bannerTone.withValues(alpha: 0.75),
                width: 1.3,
              ),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  '$bannerTag · ${entry.timestampFull.toUpperCase()}',
                  style: TextStyle(
                    fontFamily: 'monospace',
                    fontSize: 11,
                    fontWeight: FontWeight.w700,
                    color: bannerTone,
                  ),
                ),
                const SizedBox(height: 6),
                Text(
                  entry.workflowName,
                  style: TextStyle(
                    fontSize: 18,
                    fontWeight: FontWeight.w700,
                    color: cs.onSurface,
                  ),
                ),
                const SizedBox(height: 4),
                Text(
                  '${entry.triggerSource} · ${entry.durationMs} ms',
                  style: TextStyle(fontSize: 12, color: solar.secondaryText),
                ),
              ],
            ),
          ),
          const SizedBox(height: 12),
          Container(
            padding: const EdgeInsets.all(14),
            decoration: BoxDecoration(
              color: cs.primaryContainer,
              borderRadius: BorderRadius.circular(SolarTheme.cardRadius),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'TRIGGER PAYLOAD (${entry.triggerSource})',
                  style: TextStyle(
                    fontFamily: 'monospace',
                    fontSize: 11,
                    fontWeight: FontWeight.w600,
                    color: cs.primary,
                  ),
                ),
                const SizedBox(height: 6),
                Text(
                  entry.triggerPayloadJson,
                  style: TextStyle(
                    fontFamily: 'monospace',
                    fontSize: 11,
                    height: 1.45,
                    color: cs.onSurface,
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 16),
          Text(
            s.stepTraceTitle,
            style: TextStyle(
              fontSize: 15,
              fontWeight: FontWeight.w500,
              color: cs.onSurface,
            ),
          ),
          const SizedBox(height: 10),
          for (final step in entry.stepResults) ...[
            Builder(
              builder: (context) {
                final (color, icon, label) = switch (step.status) {
                  RunStatus.ok => (solar.success, Icons.check_rounded, 'OK'),
                  RunStatus.running => (
                      solar.progress,
                      Icons.schedule_rounded,
                      s.runningLabel,
                    ),
                  RunStatus.error => (
                      solar.error,
                      Icons.error_outline_rounded,
                      s.failedLabel,
                    ),
                };
                return Container(
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: cs.surface,
                    borderRadius: BorderRadius.circular(SolarTheme.cardRadius),
                    border: Border.all(
                      color: cs.outline.withValues(alpha: 0.45),
                    ),
                  ),
                  child: Row(
                    children: [
                      Container(
                        width: 34,
                        height: 34,
                        decoration: BoxDecoration(
                          color: color.withValues(alpha: isDark ? 0.22 : 0.13),
                          borderRadius: BorderRadius.circular(9),
                        ),
                        child: Icon(icon, size: 17, color: color),
                      ),
                      const SizedBox(width: 12),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Text(
                              step.title,
                              style: TextStyle(
                                fontSize: 13,
                                fontWeight: FontWeight.w500,
                                color: cs.onSurface,
                              ),
                            ),
                            const SizedBox(height: 2),
                            Text(
                              step.detail,
                              style: TextStyle(
                                fontSize: 11,
                                color: solar.secondaryText,
                              ),
                            ),
                          ],
                        ),
                      ),
                      const SizedBox(width: 8),
                      Column(
                        crossAxisAlignment: CrossAxisAlignment.end,
                        children: [
                          Text(
                            label,
                            style: TextStyle(
                              fontSize: 12,
                              fontWeight: FontWeight.w600,
                              color: color,
                            ),
                          ),
                          Text(
                            '${step.durationMs} ms',
                            style: TextStyle(
                              fontFamily: 'monospace',
                              fontSize: 11,
                              color: solar.secondaryText,
                            ),
                          ),
                        ],
                      ),
                    ],
                  ),
                );
              },
            ),
            const SizedBox(height: 8),
          ],
          if (entry.errorMessage != null) ...[
            const SizedBox(height: 8),
            Container(
              padding: const EdgeInsets.all(14),
              decoration: BoxDecoration(
                color: cs.surface,
                borderRadius: BorderRadius.circular(SolarTheme.cardRadius),
                border: Border.all(color: solar.error.withValues(alpha: 0.6)),
              ),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    s.isFr
                        ? 'DÉTAIL DE L’ERREUR (0 secret exposé · SYS-SECRETS)'
                        : 'ERROR DETAIL (0 secrets exposed · SYS-SECRETS)',
                    style: TextStyle(
                      fontSize: 11,
                      fontWeight: FontWeight.w600,
                      color: solar.error,
                    ),
                  ),
                  const SizedBox(height: 6),
                  Text(
                    entry.errorMessage!,
                    style: TextStyle(
                      fontFamily: 'monospace',
                      fontSize: 12,
                      height: 1.4,
                      color: solar.secondaryText,
                    ),
                  ),
                ],
              ),
            ),
          ],
        ],
      ),
    );
  }
}
