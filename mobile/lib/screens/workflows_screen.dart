import 'package:flutter/material.dart';

import '../app.dart';
import '../models/api_models.dart';
import '../theme/solar_theme.dart';
import '../widgets/workflow_card.dart';
import 'workflow_detail_screen.dart';

/// Workflows List with Search, Status Filters, and Group-by-Service organization.
class WorkflowsScreen extends StatefulWidget {
  const WorkflowsScreen({super.key});

  @override
  State<WorkflowsScreen> createState() => _WorkflowsScreenState();
}

class _WorkflowsScreenState extends State<WorkflowsScreen> {
  String _query = '';
  int _filter = 0; // 0 = all, 1 = active, 2 = paused
  bool _groupByService = true;

  @override
  Widget build(BuildContext context) {
    final state = AreaAppScope.of(context);
    final s = state.strings;
    final cs = context.cs;
    final solar = context.solar;
    final isDark = Theme.of(context).brightness == Brightness.dark;

    final all = state.workflows;
    final activeCount = all.where((w) => w.enabled).length;
    final pausedCount = all.length - activeCount;

    final filtered = all.where((w) {
      if (_filter == 1 && !w.enabled) return false;
      if (_filter == 2 && w.enabled) return false;
      if (_query.isNotEmpty) {
        final q = _query.toLowerCase();
        return w.name.toLowerCase().contains(q) ||
            w.routeSummary.toLowerCase().contains(q) ||
            w.triggerService.toLowerCase().contains(q);
      }
      return true;
    }).toList();

    // Group filtered workflows by triggerService in insertion order
    final grouped = <String, List<AreaWorkflow>>{};
    for (final wf in filtered) {
      grouped.putIfAbsent(wf.triggerService, () => []).add(wf);
    }

    return ListView(
      padding: const EdgeInsets.fromLTRB(24, 8, 24, 110),
      children: [
        TextField(
          onChanged: (v) => setState(() => _query = v),
          decoration: InputDecoration(
            prefixIcon: Icon(Icons.search_rounded,
                size: 20, color: solar.secondaryText),
            hintText: s.searchWorkflowHint,
          ),
        ),
        const SizedBox(height: 12),
        Wrap(
          spacing: 8,
          runSpacing: 8,
          children: [
            _buildChip(
              context,
              label: '${s.filterAll} (${all.length})',
              selected: _filter == 0,
              onTap: () => setState(() => _filter = 0),
            ),
            _buildChip(
              context,
              label: '${s.filterActive} ($activeCount)',
              selected: _filter == 1,
              onTap: () => setState(() => _filter = 1),
            ),
            _buildChip(
              context,
              label: '${s.filterPaused} ($pausedCount)',
              selected: _filter == 2,
              onTap: () => setState(() => _filter = 2),
            ),
            FilterChip(
              avatar: Icon(
                Icons.folder_outlined,
                size: 16,
                color: _groupByService ? solar.accent : solar.secondaryText,
              ),
              label: Text(s.groupByService),
              selected: _groupByService,
              showCheckmark: false,
              selectedColor: solar.accentContainer,
              backgroundColor: cs.surface,
              side: BorderSide(
                color: _groupByService
                    ? solar.accent.withValues(alpha: 0.7)
                    : cs.outline.withValues(alpha: 0.25),
              ),
              labelStyle: TextStyle(
                fontSize: 12,
                fontWeight: FontWeight.w500,
                color: _groupByService ? solar.accent : solar.secondaryText,
              ),
              onSelected: (v) => setState(() => _groupByService = v),
            ),
          ],
        ),
        const SizedBox(height: 12),
        Container(
          padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 9),
          decoration: BoxDecoration(
            color: solar.accentContainer,
            borderRadius: BorderRadius.circular(12),
            border: Border.all(
              color: solar.accent.withValues(alpha: isDark ? 0.35 : 0.2),
            ),
          ),
          child: Row(
            children: [
              Icon(Icons.info_outline_rounded, size: 16, color: solar.accent),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  s.webBuilderNotice,
                  style: TextStyle(
                    fontSize: 12,
                    fontWeight: FontWeight.w500,
                    color: cs.onSurface,
                  ),
                ),
              ),
            ],
          ),
        ),
        const SizedBox(height: 16),
        if (_groupByService)
          for (final entry in grouped.entries) ...[
            Row(
              children: [
                Container(
                  width: 8,
                  height: 8,
                  decoration: BoxDecoration(
                    color: solar.accent,
                    shape: BoxShape.circle,
                  ),
                ),
                const SizedBox(width: 8),
                Expanded(
                  child: Text(
                    entry.key,
                    style: TextStyle(
                      fontSize: 15,
                      fontWeight: FontWeight.w600,
                      color: cs.onSurface,
                    ),
                  ),
                ),
                Text(
                  '${entry.value.length}',
                  style: TextStyle(
                    fontSize: 12,
                    fontWeight: FontWeight.w600,
                    color: solar.accent,
                  ),
                ),
              ],
            ),
            const SizedBox(height: 8),
            for (final wf in entry.value) ...[
              WorkflowCard(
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
            const SizedBox(height: 8),
          ]
        else
          for (final wf in filtered) ...[
            WorkflowCard(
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
      ],
    );
  }

  Widget _buildChip(
    BuildContext context, {
    required String label,
    required bool selected,
    required VoidCallback onTap,
  }) {
    final cs = context.cs;
    final solar = context.solar;
    return ChoiceChip(
      label: Text(label),
      selected: selected,
      showCheckmark: false,
      selectedColor: solar.accentContainer,
      backgroundColor: cs.surface,
      side: BorderSide(
        color: selected ? solar.accent : cs.outline.withValues(alpha: 0.25),
      ),
      labelStyle: TextStyle(
        fontSize: 12,
        fontWeight: FontWeight.w500,
        color: selected ? solar.accent : solar.secondaryText,
      ),
      onSelected: (_) => onTap(),
    );
  }
}
