import 'package:flutter/material.dart';

import '../app.dart';
import '../models/api_models.dart';
import '../theme/solar_theme.dart';
import '../widgets/activity_card.dart';
import '../widgets/solar_choice_chip.dart';
import 'execution_log_screen.dart';

class ActivityScreen extends StatefulWidget {
  const ActivityScreen({super.key});

  @override
  State<ActivityScreen> createState() => _ActivityScreenState();
}

class _ActivityScreenState extends State<ActivityScreen> {
  int _filter = 0;

  @override
  Widget build(BuildContext context) {
    final state = AreaAppScope.of(context);
    final s = state.strings;
    final cs = context.cs;
    final solar = context.solar;

    final filtered = state.logs.where((log) {
      if (_filter == 1) return log.status == RunStatus.ok;
      if (_filter == 2) return log.status == RunStatus.running;
      if (_filter == 3) return log.status == RunStatus.error;
      return true;
    }).toList();

    return ListView(
      padding: const EdgeInsets.fromLTRB(24, 8, 24, 110),
      children: [
        Wrap(
          spacing: 8,
          runSpacing: 8,
          children: [
            SolarChoiceChip(
              label: '${s.filterAll} (${state.logs.length})',
              selected: _filter == 0,
              onSelected: () => setState(() => _filter = 0),
            ),
            SolarChoiceChip(
              label: s.filterSucceeded,
              selected: _filter == 1,
              onSelected: () => setState(() => _filter = 1),
            ),
            SolarChoiceChip(
              label: s.runningLabel,
              selected: _filter == 2,
              onSelected: () => setState(() => _filter = 2),
            ),
            SolarChoiceChip(
              label: s.filterErrors,
              selected: _filter == 3,
              onSelected: () => setState(() => _filter = 3),
            ),
          ],
        ),
        const SizedBox(height: 12),
        if (state.isDemoMode) ...[
          Container(
            padding: const EdgeInsets.all(14),
            decoration: BoxDecoration(
              color: solar.accentContainer,
              borderRadius: BorderRadius.circular(14),
              border: Border.all(color: solar.accent.withValues(alpha: 0.45)),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  '◷ 1 ${s.pendingReviewHeader}',
                  style: TextStyle(
                    fontSize: 11,
                    fontWeight: FontWeight.w700,
                    color: solar.accent,
                  ),
                ),
                const SizedBox(height: 5),
                Text(
                  s.isFr
                      ? 'Brouillon réponse support · Suspendu à 09:04 · Approuvez ou rejetez depuis le client Web.'
                      : 'Support reply draft · Suspended at 09:04 · Approve or reject from the Web client.',
                  style: TextStyle(
                    fontSize: 12,
                    height: 1.4,
                    color: cs.onSurface,
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 16),
          Text(
            s.isFr ? 'Aujourd’hui · 7 décembre' : 'Today · December 7',
            style: TextStyle(
              fontSize: 15,
              fontWeight: FontWeight.w500,
              color: cs.onSurface,
            ),
          ),
          const SizedBox(height: 10),
        ] else if (filtered.isEmpty) ...[
          const SizedBox(height: 16),
          Text(
            s.isFr
                ? 'Aucune exécution enregistrée pour le moment.'
                : 'No executions recorded yet.',
            style: TextStyle(fontSize: 14, color: solar.secondaryText),
          ),
        ],
        for (final log in filtered) ...[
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
        if (filtered.isEmpty)
          Padding(
            padding: const EdgeInsets.symmetric(vertical: 32),
            child: Text(
              s.isFr
                  ? 'Aucune exécution dans ce filtre.'
                  : 'No runs in this filter.',
              textAlign: TextAlign.center,
              style: TextStyle(color: solar.secondaryText),
            ),
          ),
      ],
    );
  }
}
