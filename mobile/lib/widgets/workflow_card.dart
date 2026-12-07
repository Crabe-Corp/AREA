import 'package:flutter/material.dart';

import '../l10n/app_strings.dart';
import '../models/api_models.dart';
import '../theme/solar_theme.dart';
import 'compact_toggle.dart';

/// Outlined workflow card with compact 40x22 toggle, route summary, and status footer.
class WorkflowCard extends StatelessWidget {
  const WorkflowCard({
    super.key,
    required this.workflow,
    required this.strings,
    required this.onToggle,
    required this.onTap,
    this.reduceMotion = false,
  });

  final AreaWorkflow workflow;
  final AppStrings strings;
  final ValueChanged<bool> onToggle;
  final VoidCallback onTap;
  final bool reduceMotion;

  @override
  Widget build(BuildContext context) {
    final cs = context.cs;
    final solar = context.solar;
    final isDark = Theme.of(context).brightness == Brightness.dark;

    final (statusColor, iconData, statusPrefix) = switch (workflow.lastStatus) {
      RunStatus.ok => (
          solar.success,
          Icons.check_rounded,
          strings.succeededLabel,
        ),
      RunStatus.running => (
          solar.progress,
          Icons.schedule_rounded,
          strings.runningLabel,
        ),
      RunStatus.error => (
          solar.error,
          Icons.error_outline_rounded,
          strings.failedLabel,
        ),
    };

    return Material(
      color: cs.surface,
      borderRadius: BorderRadius.circular(SolarTheme.cardRadius),
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(SolarTheme.cardRadius),
        child: Container(
          padding: const EdgeInsets.fromLTRB(16, 10, 8, 12),
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(SolarTheme.cardRadius),
            border: Border.all(
              color: cs.outline.withValues(alpha: isDark ? 0.6 : 0.55),
            ),
          ),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Expanded(
                    child: Padding(
                      padding: const EdgeInsets.only(top: 4),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            workflow.name,
                            style: TextStyle(
                              fontSize: 16,
                              fontWeight: FontWeight.w500,
                              color: cs.onSurface,
                            ),
                          ),
                          const SizedBox(height: 4),
                          Text(
                            workflow.routeSummary,
                            style: TextStyle(
                              fontSize: 13,
                              color: solar.secondaryText,
                            ),
                          ),
                          const SizedBox(height: 2),
                          Text(
                            workflow.conditionSummary ?? strings.noCondition,
                            style: TextStyle(
                              fontSize: 12,
                              fontWeight: FontWeight.w500,
                              color: solar.secondaryText,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                  CompactToggle(
                    value: workflow.enabled,
                    onChanged: onToggle,
                    reduceMotion: reduceMotion,
                    semanticLabel:
                        '${workflow.enabled ? strings.activeLabel : strings.pausedLabel} · ${workflow.name}',
                  ),
                ],
              ),
              const SizedBox(height: 10),
              Padding(
                padding: const EdgeInsets.only(right: 8),
                child: Divider(
                  height: 1,
                  color: cs.outline.withValues(alpha: 0.22),
                ),
              ),
              const SizedBox(height: 8),
              Padding(
                padding: const EdgeInsets.only(right: 8),
                child: Row(
                  children: [
                    Icon(iconData, size: 15, color: statusColor),
                    const SizedBox(width: 6),
                    Expanded(
                      child: Text(
                        '$statusPrefix · ${workflow.lastRunLabel}',
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: TextStyle(
                          fontSize: 12,
                          fontWeight: FontWeight.w500,
                          color: statusColor,
                        ),
                      ),
                    ),
                    Text(
                      workflow.enabled
                          ? strings.activeLabel
                          : strings.pausedLabel,
                      style: TextStyle(
                        fontSize: 11,
                        fontWeight: FontWeight.w600,
                        color: workflow.enabled
                            ? cs.primary
                            : solar.secondaryText,
                      ),
                    ),
                    const SizedBox(width: 2),
                    Icon(
                      Icons.chevron_right_rounded,
                      size: 16,
                      color: solar.secondaryText,
                    ),
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}
