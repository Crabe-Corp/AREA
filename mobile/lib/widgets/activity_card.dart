import 'package:flutter/material.dart';

import '../l10n/app_strings.dart';
import '../models/api_models.dart';
import '../theme/solar_theme.dart';

/// Outlined card ("case") for recent workflow execution activity.
class ActivityCard extends StatelessWidget {
  const ActivityCard({
    super.key,
    required this.entry,
    required this.strings,
    this.onTap,
  });

  final ExecutionLogEntry entry;
  final AppStrings strings;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final cs = context.cs;
    final solar = context.solar;
    final isDark = Theme.of(context).brightness == Brightness.dark;

    final (statusColor, iconData, statusText) = switch (entry.status) {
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

    return Semantics(
      button: onTap != null,
      label: '${entry.workflowName}, $statusText, ${entry.timeLabel}',
      child: Material(
        color: cs.surface,
        borderRadius: BorderRadius.circular(SolarTheme.cardRadius),
        child: InkWell(
          onTap: onTap,
          borderRadius: BorderRadius.circular(SolarTheme.cardRadius),
          child: Container(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 11),
            decoration: BoxDecoration(
              borderRadius: BorderRadius.circular(SolarTheme.cardRadius),
              border: Border.all(
                color: cs.outline.withValues(alpha: isDark ? 0.5 : 0.45),
              ),
            ),
            child: Row(
              children: [
                Container(
                  width: 36,
                  height: 36,
                  decoration: BoxDecoration(
                    color: statusColor.withValues(alpha: isDark ? 0.22 : 0.13),
                    borderRadius: BorderRadius.circular(10),
                  ),
                  child: Icon(iconData, size: 18, color: statusColor),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        entry.workflowName,
                        maxLines: 1,
                        overflow: TextOverflow.ellipsis,
                        style: TextStyle(
                          fontSize: 14,
                          fontWeight: FontWeight.w500,
                          color: cs.onSurface,
                        ),
                      ),
                      const SizedBox(height: 2),
                      Text(
                        entry.subtitle,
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
                const SizedBox(width: 8),
                Column(
                  crossAxisAlignment: CrossAxisAlignment.end,
                  children: [
                    Text(
                      statusText,
                      style: TextStyle(
                        fontSize: 12,
                        fontWeight: FontWeight.w500,
                        color: statusColor,
                      ),
                    ),
                    const SizedBox(height: 2),
                    Text(
                      entry.timeLabel,
                      style: TextStyle(
                        fontSize: 11,
                        color: solar.secondaryText,
                      ),
                    ),
                  ],
                ),
                const SizedBox(width: 4),
                Icon(
                  Icons.chevron_right_rounded,
                  size: 18,
                  color: solar.secondaryText,
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }
}
