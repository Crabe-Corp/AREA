import 'package:flutter/material.dart';

import '../app.dart';
import '../theme/solar_theme.dart';
import '../widgets/activity_card.dart';
import '../widgets/compact_toggle.dart';
import 'execution_log_screen.dart';

/// Screen 06 — Workflow Detail (1 Trigger + 1 Condition + 4 REActions Read-Only Pipeline).
class WorkflowDetailScreen extends StatelessWidget {
  const WorkflowDetailScreen({super.key, required this.workflowId});

  final String workflowId;

  @override
  Widget build(BuildContext context) {
    final state = AreaAppScope.of(context);
    final s = state.strings;
    final cs = context.cs;
    final solar = context.solar;
    final isDark = Theme.of(context).brightness == Brightness.dark;

    final wf = state.workflows.firstWhere(
      (w) => w.id == workflowId,
      orElse: () => state.workflows.first,
    );
    final wfLogs = state.logsForWorkflow(wf.id);

    return Scaffold(
      appBar: AppBar(
        title: Text(wf.name, overflow: TextOverflow.ellipsis),
        actions: [
          Padding(
            padding: const EdgeInsets.only(right: 12),
            child: CompactToggle(
              value: wf.enabled,
              reduceMotion: state.reduceAnimations,
              semanticLabel: '${wf.name} toggle',
              onChanged: (v) => state.toggleWorkflow(wf.id, v),
            ),
          ),
        ],
      ),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(24, 8, 24, 32),
        children: [
          // Stats strip
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
            decoration: BoxDecoration(
              color: cs.primaryContainer,
              borderRadius: BorderRadius.circular(SolarTheme.cardRadius),
            ),
            child: Row(
              children: [
                _StatItem(
                  value: '${wf.totalRuns}',
                  label: s.isFr ? 'Exécutions' : 'Runs',
                ),
                _StatItem(
                  value: '${wf.successRatePercent} %',
                  label: s.isFr ? 'Taux succès' : 'Success rate',
                ),
                _StatItem(
                  value: '${wf.avgDurationMs} ms',
                  label: s.isFr ? 'Durée moy.' : 'Avg duration',
                ),
              ],
            ),
          ),
          const SizedBox(height: 18),
          Text(
            s.executionChainTitle,
            style: TextStyle(
              fontSize: 16,
              fontWeight: FontWeight.w500,
              color: cs.onSurface,
            ),
          ),
          const SizedBox(height: 10),
          for (final step in wf.steps) ...[
            Builder(
              builder: (context) {
                final (tone, icon) = switch (step.kind) {
                  'trigger' => (cs.primary, Icons.bolt_rounded),
                  'condition' => (solar.progress, Icons.call_split_rounded),
                  _ => (solar.success, Icons.check_rounded),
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
                          color: tone.withValues(alpha: isDark ? 0.22 : 0.13),
                          borderRadius: BorderRadius.circular(9),
                        ),
                        child: Icon(icon, size: 17, color: tone),
                      ),
                      const SizedBox(width: 12),
                      Expanded(
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Wrap(
                              spacing: 8,
                              crossAxisAlignment: WrapCrossAlignment.center,
                              children: [
                                Text(
                                  step.badge,
                                  style: TextStyle(
                                    fontFamily: 'monospace',
                                    fontSize: 10,
                                    fontWeight: FontWeight.w700,
                                    color: tone,
                                  ),
                                ),
                                Text(
                                  step.serviceAndAction,
                                  style: TextStyle(
                                    fontSize: 13,
                                    fontWeight: FontWeight.w500,
                                    color: cs.onSurface,
                                  ),
                                ),
                              ],
                            ),
                            const SizedBox(height: 3),
                            Text(
                              step.description,
                              style: TextStyle(
                                fontSize: 11,
                                color: solar.secondaryText,
                              ),
                            ),
                          ],
                        ),
                      ),
                    ],
                  ),
                );
              },
            ),
            const SizedBox(height: 8),
          ],
          if (wfLogs.isNotEmpty) ...[
            const SizedBox(height: 12),
            Text(
              s.lastRun,
              style: TextStyle(
                fontSize: 16,
                fontWeight: FontWeight.w500,
                color: cs.onSurface,
              ),
            ),
            const SizedBox(height: 8),
            for (final log in wfLogs) ...[
              ActivityCard(
                entry: log,
                strings: s,
                onTap: () {
                  Navigator.of(context).push(
                    MaterialPageRoute<void>(
                      builder: (_) => ExecutionLogScreen(entry: log),
                    ),
                  );
                },
              ),
              const SizedBox(height: 8),
            ],
          ],
        ],
      ),
    );
  }
}

class _StatItem extends StatelessWidget {
  const _StatItem({required this.value, required this.label});

  final String value;
  final String label;

  @override
  Widget build(BuildContext context) {
    return Expanded(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            value,
            style: TextStyle(
              fontSize: 18,
              fontWeight: FontWeight.w700,
              color: context.cs.primary,
            ),
          ),
          const SizedBox(height: 2),
          Text(
            label,
            style: TextStyle(
              fontSize: 11,
              color: context.solar.secondaryText,
            ),
          ),
        ],
      ),
    );
  }
}
