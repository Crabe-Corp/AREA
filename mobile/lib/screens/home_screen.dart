import 'package:flutter/material.dart';

import '../app.dart';
import '../l10n/app_strings.dart';
import '../theme/solar_theme.dart';
import '../widgets/activity_card.dart';
import '../widgets/solar_orbit_mark.dart';
import '../widgets/workflow_card.dart';
import 'execution_log_screen.dart';
import 'workflow_detail_screen.dart';

/// Home screen (Accueil) with Hero Summary, My Workflows (compact toggles),
/// boxed Recent Activity cards, plus Loading / Empty / Offline states.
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
    final pinnedWorkflows = state.workflows.take(3).toList();
    final recentLogs = state.logs.take(3).toList();

    return ListView(
      padding: const EdgeInsets.fromLTRB(24, 12, 24, 110),
      children: [
        // Hero summary card
        Container(
          padding: const EdgeInsets.all(16),
          decoration: BoxDecoration(
            color: cs.primary,
            borderRadius: BorderRadius.circular(SolarTheme.cardRadius),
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
                        fontSize: 12,
                        fontWeight: FontWeight.w500,
                        color: cs.onPrimary.withValues(alpha: 0.85),
                      ),
                    ),
                    const SizedBox(height: 6),
                    Text(
                      '12 ${s.executionsWord}',
                      style: TextStyle(
                        fontSize: 28,
                        fontWeight: FontWeight.w700,
                        color: cs.onPrimary,
                      ),
                    ),
                    const SizedBox(height: 8),
                    Text(
                      s.isFr
                          ? '10 réussies  ·  1 en cours  ·  1 erreur'
                          : '10 succeeded  ·  1 running  ·  1 failed',
                      style: TextStyle(
                        fontSize: 13,
                        color: cs.onPrimary.withValues(alpha: 0.92),
                      ),
                    ),
                    const SizedBox(height: 4),
                    Text(
                      s.isFr
                          ? '${state.activeWorkflowCount} workflows actifs sur ${state.workflows.length}'
                          : '${state.activeWorkflowCount} of ${state.workflows.length} workflows active',
                      style: TextStyle(
                        fontSize: 12,
                        fontWeight: FontWeight.w600,
                        color: cs.onPrimary,
                      ),
                    ),
                  ],
                ),
              ),
              const SizedBox(width: 12),
              SolarOrbitMark(color: cs.onPrimary, size: 58),
            ],
          ),
        ),
        const SizedBox(height: 20),

        // Mes workflows header
        Row(
          children: [
            Expanded(
              child: Text(
                s.myWorkflows,
                style: TextStyle(
                  fontSize: 20,
                  fontWeight: FontWeight.w500,
                  color: cs.onSurface,
                ),
              ),
            ),
            Text(
              '${state.activeWorkflowCount} ${s.filterActive.toLowerCase()} / ${state.workflows.length}',
              style: TextStyle(
                fontSize: 12,
                fontWeight: FontWeight.w600,
                color: cs.primary,
              ),
            ),
          ],
        ),
        const SizedBox(height: 12),
        for (final wf in pinnedWorkflows) ...[
          WorkflowCard(
            workflow: wf,
            strings: s,
            reduceMotion: state.reduceAnimations,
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

        const SizedBox(height: 12),

        // Activité récente header + boxed cards
        Row(
          children: [
            Expanded(
              child: Text(
                s.recentActivity,
                style: TextStyle(
                  fontSize: 20,
                  fontWeight: FontWeight.w500,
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
        Center(child: SolarOrbitMark(color: cs.primary, size: 64)),
        const SizedBox(height: 20),
        Text(
          strings.loadingTitle,
          textAlign: TextAlign.center,
          style: TextStyle(
            fontSize: 22,
            fontWeight: FontWeight.w600,
            color: cs.onSurface,
          ),
        ),
        const SizedBox(height: 8),
        Text(
          strings.loadingSubtitle,
          textAlign: TextAlign.center,
          style: TextStyle(fontSize: 14, color: solar.secondaryText),
        ),
        const SizedBox(height: 28),
        for (int i = 0; i < 3; i++) ...[
          Container(
            height: 88,
            padding: const EdgeInsets.all(16),
            decoration: BoxDecoration(
              color: cs.surface,
              borderRadius: BorderRadius.circular(SolarTheme.cardRadius),
              border: Border.all(color: cs.outline.withValues(alpha: 0.35)),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                Container(
                  height: 14,
                  width: 180,
                  decoration: BoxDecoration(
                    color: cs.primaryContainer,
                    borderRadius: BorderRadius.circular(6),
                  ),
                ),
                const SizedBox(height: 10),
                Container(
                  height: 12,
                  width: 240,
                  decoration: BoxDecoration(
                    color: cs.outline.withValues(alpha: 0.2),
                    borderRadius: BorderRadius.circular(6),
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 12),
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
            SolarOrbitMark(color: cs.primary, size: 72),
            const SizedBox(height: 20),
            Text(
              strings.emptyTitle,
              style: TextStyle(
                fontSize: 22,
                fontWeight: FontWeight.w600,
                color: cs.onSurface,
              ),
            ),
            const SizedBox(height: 10),
            Text(
              strings.emptySubtitle,
              textAlign: TextAlign.center,
              style: TextStyle(
                  fontSize: 14, height: 1.45, color: solar.secondaryText),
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
            SolarOrbitMark(color: solar.error, size: 72),
            const SizedBox(height: 20),
            Text(
              strings.offlineTitle,
              style: TextStyle(
                fontSize: 22,
                fontWeight: FontWeight.w600,
                color: cs.onSurface,
              ),
            ),
            const SizedBox(height: 10),
            Text(
              strings.offlineSubtitle,
              textAlign: TextAlign.center,
              style: TextStyle(
                  fontSize: 14, height: 1.45, color: solar.secondaryText),
            ),
            const SizedBox(height: 20),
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
