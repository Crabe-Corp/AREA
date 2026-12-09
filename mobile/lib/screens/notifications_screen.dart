import 'package:flutter/material.dart';

import '../app.dart';
import '../models/api_models.dart';
import '../theme/solar_theme.dart';
import 'execution_log_screen.dart';

/// Screen 11 — Notifications Center (accessible from header Bell icon).
class NotificationsScreen extends StatefulWidget {
  const NotificationsScreen({super.key});

  @override
  State<NotificationsScreen> createState() => _NotificationsScreenState();
}

class _NotificationsScreenState extends State<NotificationsScreen> {
  int _filter = 0; // 0 = all, 1 = unread, 2 = errors

  @override
  Widget build(BuildContext context) {
    final state = AreaAppScope.of(context);
    final s = state.strings;
    final cs = context.cs;
    final solar = context.solar;
    final isDark = Theme.of(context).brightness == Brightness.dark;

    final list = state.notifications.where((n) {
      if (_filter == 1) return n.unread;
      if (_filter == 2) return n.status == RunStatus.error;
      return true;
    }).toList();

    return Scaffold(
      appBar: AppBar(
        title: Text(s.notificationsTitle),
        actions: [
          TextButton(
            onPressed: state.markAllNotificationsRead,
            child: Text(s.markAllRead),
          ),
          const SizedBox(width: 8),
        ],
      ),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(24, 8, 24, 32),
        children: [
          Wrap(
            spacing: 8,
            children: [
              _chip(
                  context, '${s.filterAll} (${state.notifications.length})', 0),
              _chip(
                context,
                '${s.unreadFilter} (${state.unreadNotificationCount})',
                1,
              ),
              _chip(context, s.alertsFilter, 2),
            ],
          ),
          const SizedBox(height: 14),
          for (final nf in list) ...[
            Builder(
              builder: (context) {
                final (tone, icon) = switch (nf.status) {
                  RunStatus.ok => (solar.success, Icons.check_rounded),
                  RunStatus.running => (solar.progress, Icons.link_rounded),
                  RunStatus.error => (solar.error, Icons.error_outline_rounded),
                };
                return Material(
                  color: nf.unread ? cs.primaryContainer : cs.surface,
                  borderRadius: BorderRadius.circular(SolarTheme.cardRadius),
                  child: InkWell(
                    borderRadius: BorderRadius.circular(SolarTheme.cardRadius),
                    onTap: () {
                      state.markNotificationRead(nf.id);
                      if (nf.linkedLogId != null) {
                        final log = state.findLogById(nf.linkedLogId!);
                        if (log != null) {
                          Navigator.of(context).push(
                            MaterialPageRoute<void>(
                              builder: (_) => ExecutionLogScreen(entry: log),
                            ),
                          );
                        }
                      }
                    },
                    child: Container(
                      padding: const EdgeInsets.all(14),
                      decoration: BoxDecoration(
                        borderRadius:
                            BorderRadius.circular(SolarTheme.cardRadius),
                        border: Border.all(
                          color: nf.unread
                              ? cs.primary.withValues(alpha: 0.75)
                              : cs.outline.withValues(alpha: 0.45),
                          width: nf.unread ? 1.3 : 1,
                        ),
                      ),
                      child: Row(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Container(
                            width: 36,
                            height: 36,
                            decoration: BoxDecoration(
                              color:
                                  tone.withValues(alpha: isDark ? 0.22 : 0.14),
                              borderRadius: BorderRadius.circular(10),
                            ),
                            child: Icon(icon, size: 18, color: tone),
                          ),
                          const SizedBox(width: 12),
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  nf.title,
                                  style: TextStyle(
                                    fontSize: 13,
                                    fontWeight: FontWeight.w700,
                                    color: cs.onSurface,
                                  ),
                                ),
                                const SizedBox(height: 4),
                                Text(
                                  nf.description,
                                  style: TextStyle(
                                    fontSize: 12,
                                    height: 1.4,
                                    color: solar.secondaryText,
                                  ),
                                ),
                                const SizedBox(height: 6),
                                Text(
                                  nf.timeLabel,
                                  style: TextStyle(
                                    fontSize: 11,
                                    fontWeight: FontWeight.w500,
                                    color: nf.unread
                                        ? cs.primary
                                        : solar.secondaryText,
                                  ),
                                ),
                              ],
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                );
              },
            ),
            const SizedBox(height: 10),
          ],
        ],
      ),
    );
  }

  Widget _chip(BuildContext context, String label, int idx) {
    final cs = context.cs;
    final solar = context.solar;
    final selected = _filter == idx;
    return ChoiceChip(
      label: Text(label),
      selected: selected,
      showCheckmark: false,
      selectedColor: cs.primaryContainer,
      backgroundColor: cs.surface,
      side: BorderSide(
        color: selected ? cs.primary : cs.outline.withValues(alpha: 0.45),
      ),
      labelStyle: TextStyle(
        fontSize: 12,
        fontWeight: FontWeight.w500,
        color: selected ? cs.primary : solar.secondaryText,
      ),
      onSelected: (_) => setState(() => _filter = idx),
    );
  }
}
