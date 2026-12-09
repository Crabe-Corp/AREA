import 'package:flutter/material.dart';

import '../app.dart';
import '../l10n/app_strings.dart';
import '../models/api_models.dart';
import '../theme/solar_theme.dart';
import '../widgets/activity_card.dart';
import '../widgets/compact_toggle.dart';
import '../widgets/solar_orbit_mark.dart';
import 'execution_log_screen.dart';
import 'workflow_detail_screen.dart';

class HomeScreen extends StatelessWidget {
  const HomeScreen({super.key, required this.onOpenActivityTab});

  final VoidCallback onOpenActivityTab;

  @override
  Widget build(BuildContext context) {
    final state = AreaAppScope.of(context);
    final s = state.strings;

    return switch (state.homeState) {
      HomeViewState.loading => _HomeLoadingState(strings: s),
      HomeViewState.empty => _HomeEmptyState(strings: s),
      HomeViewState.offline => _HomeOfflineState(
          strings: s,
          onRetry: () => state.setHomeState(HomeViewState.ready),
        ),
      HomeViewState.ready => _HomeReadyBody(
          onOpenActivityTab: onOpenActivityTab,
        ),
    };
  }
}

class _HomeReadyBody extends StatelessWidget {
  const _HomeReadyBody({required this.onOpenActivityTab});

  final VoidCallback onOpenActivityTab;

  @override
  Widget build(BuildContext context) {
    final state = AreaAppScope.of(context);
    final s = state.strings;
    final cs = context.cs;
    final solar = context.solar;
    final isDark = Theme.of(context).brightness == Brightness.dark;

    final pinnedWorkflows = state.workflows.take(2).toList();
    final recentLogs = state.logs.take(2).toList();
    final totalRuns = state.isDemoMode ? 12 : state.logs.length;
    final okRuns = state.isDemoMode
        ? 10
        : state.logs.where((l) => l.status == RunStatus.ok).length;
    final errRuns = state.isDemoMode
        ? 1
        : state.logs.where((l) => l.status == RunStatus.error).length;

    return RefreshIndicator(
      onRefresh: state.syncWithBackend,
      child: ListView(
        padding: const EdgeInsets.fromLTRB(24, 12, 24, 110),
        children: [
          Container(
            padding: const EdgeInsets.all(18),
            decoration: BoxDecoration(
              color: solar.accentContainer,
              borderRadius: BorderRadius.circular(16),
              border: Border.all(
                color: solar.accent.withValues(alpha: isDark ? 0.45 : 0.28),
              ),
            ),
            child: Row(
              children: [
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        s.todayHeader,
                        style: TextStyle(
                          fontSize: 11,
                          fontWeight: FontWeight.w700,
                          letterSpacing: 0.6,
                          color: solar.accent,
                        ),
                      ),
                      const SizedBox(height: 6),
                      Text(
                        '$totalRuns ${s.executionsWord}',
                        style: TextStyle(
                          fontSize: 26,
                          fontWeight: FontWeight.w700,
                          color: cs.onSurface,
                        ),
                      ),
                      const SizedBox(height: 12),
                      Wrap(
                        spacing: 8,
                        runSpacing: 6,
                        children: [
                          _MiniStatChip(
                            label: s.isFr
                                ? '${state.activeWorkflowCount} actifs'
                                : '${state.activeWorkflowCount} active',
                            tone: cs.primary,
                            bg: cs.surface,
                          ),
                          _MiniStatChip(
                            label: s.isFr ? '$okRuns réussies' : '$okRuns ok',
                            tone: solar.success,
                            bg: cs.surface,
                          ),
                          _MiniStatChip(
                            label: s.isFr
                                ? '$errRuns ${errRuns > 1 ? 'erreurs' : 'erreur'}'
                                : '$errRuns ${errRuns > 1 ? 'errors' : 'error'}',
                            tone: solar.error,
                            bg: cs.surface,
                          ),
                        ],
                      ),
                    ],
                  ),
                ),
                const SizedBox(width: 12),
                SolarOrbitMark(color: solar.accent, size: 54),
              ],
            ),
          ),
          const SizedBox(height: 24),
          Row(
            children: [
              Expanded(
                child: Text(
                  s.myWorkflows,
                  style: TextStyle(
                    fontSize: 19,
                    fontWeight: FontWeight.w600,
                    color: cs.onSurface,
                  ),
                ),
              ),
              Text(
                '${state.activeWorkflowCount}/${state.workflows.length}',
                style: TextStyle(
                  fontSize: 12,
                  fontWeight: FontWeight.w600,
                  color: solar.accent,
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),
          for (final wf in pinnedWorkflows) ...[
            _CompactHomeWorkflowTile(
              workflow: wf,
              strings: s,
              onToggle: (v) => state.toggleWorkflow(wf.id, v),
              onTap: () {
                Navigator.of(context).push(
                  MaterialPageRoute<void>(
                    builder: (_) => WorkflowDetailScreen(workflowId: wf.id),
                  ),
                );
              },
            ),
            const SizedBox(height: 10),
          ],
          const SizedBox(height: 16),
          Row(
            children: [
              Expanded(
                child: Text(
                  s.recentActivity,
                  style: TextStyle(
                    fontSize: 19,
                    fontWeight: FontWeight.w600,
                    color: cs.onSurface,
                  ),
                ),
              ),
              TextButton(
                onPressed: onOpenActivityTab,
                child: Text(s.seeAll),
              ),
            ],
          ),
          const SizedBox(height: 6),
          for (final log in recentLogs) ...[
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
      ),
    );
  }
}

class _CompactHomeWorkflowTile extends StatelessWidget {
  const _CompactHomeWorkflowTile({
    required this.workflow,
    required this.strings,
    required this.onToggle,
    required this.onTap,
  });

  final AreaWorkflow workflow;
  final AppStrings strings;
  final ValueChanged<bool> onToggle;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final cs = context.cs;
    final solar = context.solar;
    final isDark = Theme.of(context).brightness == Brightness.dark;

    return Material(
      color: cs.surface,
      borderRadius: BorderRadius.circular(14),
      child: InkWell(
        borderRadius: BorderRadius.circular(14),
        onTap: onTap,
        child: Container(
          padding: const EdgeInsets.fromLTRB(14, 12, 8, 12),
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(14),
            border: Border.all(
              color: cs.outline.withValues(alpha: isDark ? 0.35 : 0.24),
            ),
          ),
          child: Row(
            children: [
              Container(
                width: 8,
                height: 36,
                decoration: BoxDecoration(
                  color: workflow.enabled
                      ? solar.accent
                      : cs.outline.withValues(alpha: 0.35),
                  borderRadius: BorderRadius.circular(4),
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      workflow.name,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: TextStyle(
                        fontSize: 15,
                        fontWeight: FontWeight.w600,
                        color: cs.onSurface,
                      ),
                    ),
                    const SizedBox(height: 3),
                    Text(
                      workflow.routeSummary,
                      maxLines: 1,
                      overflow: TextOverflow.ellipsis,
                      style: TextStyle(
                        fontSize: 12,
                        color: solar.secondaryText,
                      ),
                    ),
                  ],
                ),
              ),
              CompactToggle(
                value: workflow.enabled,
                onChanged: onToggle,
                semanticLabel:
                    '${workflow.enabled ? strings.activeLabel : strings.pausedLabel} · ${workflow.name}',
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _MiniStatChip extends StatelessWidget {
  const _MiniStatChip({
    required this.label,
    required this.tone,
    required this.bg,
  });

  final String label;
  final Color tone;
  final Color bg;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 5),
      decoration: BoxDecoration(
        color: bg,
        borderRadius: BorderRadius.circular(8),
      ),
      child: Text(
        label,
        style: TextStyle(
          fontSize: 11,
          fontWeight: FontWeight.w600,
          color: tone,
        ),
      ),
    );
  }
}

class _HomeLoadingState extends StatelessWidget {
  const _HomeLoadingState({required this.strings});
  final AppStrings strings;

  @override
  Widget build(BuildContext context) {
    final cs = context.cs;
    final solar = context.solar;
    return ListView(
      padding: const EdgeInsets.fromLTRB(24, 36, 24, 110),
      children: [
        Center(
          child: Container(
            width: 84,
            height: 84,
            alignment: Alignment.center,
            decoration: BoxDecoration(
              color: solar.accentContainer,
              shape: BoxShape.circle,
            ),
            child: SolarOrbitMark(color: solar.accent, size: 48),
          ),
        ),
        const SizedBox(height: 18),
        Text(
          strings.loadingTitle,
          textAlign: TextAlign.center,
          style: TextStyle(
            fontSize: 20,
            fontWeight: FontWeight.w600,
            color: cs.onSurface,
          ),
        ),
        const SizedBox(height: 6),
        Text(
          strings.loadingSubtitle,
          textAlign: TextAlign.center,
          style: TextStyle(fontSize: 13, color: solar.secondaryText),
        ),
        const SizedBox(height: 28),
        for (int i = 0; i < 2; i++) ...[
          Container(
            height: 74,
            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
            decoration: BoxDecoration(
              color: cs.surface,
              borderRadius: BorderRadius.circular(14),
              border: Border.all(color: cs.outline.withValues(alpha: 0.22)),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                Container(
                  height: 12,
                  width: 160,
                  decoration: BoxDecoration(
                    color: solar.accentContainer,
                    borderRadius: BorderRadius.circular(6),
                  ),
                ),
                const SizedBox(height: 10),
                Container(
                  height: 10,
                  width: 220,
                  decoration: BoxDecoration(
                    color: cs.outline.withValues(alpha: 0.14),
                    borderRadius: BorderRadius.circular(6),
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 10),
        ],
      ],
    );
  }
}

class _HomeEmptyState extends StatelessWidget {
  const _HomeEmptyState({required this.strings});
  final AppStrings strings;

  @override
  Widget build(BuildContext context) {
    final cs = context.cs;
    final solar = context.solar;
    return Center(
      child: Padding(
        padding: const EdgeInsets.fromLTRB(32, 0, 32, 100),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Container(
              width: 88,
              height: 88,
              alignment: Alignment.center,
              decoration: BoxDecoration(
                color: solar.accentContainer,
                shape: BoxShape.circle,
              ),
              child: SolarOrbitMark(color: solar.accent, size: 52),
            ),
            const SizedBox(height: 20),
            Text(
              strings.emptyTitle,
              style: TextStyle(
                fontSize: 20,
                fontWeight: FontWeight.w600,
                color: cs.onSurface,
              ),
            ),
            const SizedBox(height: 8),
            Text(
              strings.emptySubtitle,
              textAlign: TextAlign.center,
              style: TextStyle(
                  fontSize: 13, height: 1.45, color: solar.secondaryText),
            ),
          ],
        ),
      ),
    );
  }
}

class _HomeOfflineState extends StatelessWidget {
  const _HomeOfflineState({required this.strings, required this.onRetry});
  final AppStrings strings;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    final cs = context.cs;
    final solar = context.solar;
    return Center(
      child: Padding(
        padding: const EdgeInsets.fromLTRB(32, 0, 32, 100),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Container(
              width: 88,
              height: 88,
              alignment: Alignment.center,
              decoration: BoxDecoration(
                color: solar.error.withValues(alpha: 0.12),
                shape: BoxShape.circle,
              ),
              child: SolarOrbitMark(color: solar.error, size: 52),
            ),
            const SizedBox(height: 20),
            Text(
              strings.offlineTitle,
              style: TextStyle(
                fontSize: 20,
                fontWeight: FontWeight.w600,
                color: cs.onSurface,
              ),
            ),
            const SizedBox(height: 8),
            Text(
              strings.offlineSubtitle,
              textAlign: TextAlign.center,
              style: TextStyle(
                  fontSize: 13, height: 1.45, color: solar.secondaryText),
            ),
            const SizedBox(height: 22),
            FilledButton.icon(
              onPressed: onRetry,
              icon: const Icon(Icons.refresh_rounded, size: 18),
              label: Text(strings.retry),
            ),
          ],
        ),
      ),
    );
  }
}
