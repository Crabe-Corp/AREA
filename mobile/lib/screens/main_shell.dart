import 'package:flutter/material.dart';

import '../app.dart';
import '../theme/solar_theme.dart';
import '../widgets/floating_nav_bar.dart';
import '../widgets/solar_orbit_mark.dart';
import 'activity_screen.dart';
import 'home_screen.dart';
import 'notifications_screen.dart';
import 'services_screen.dart';
import 'settings_screen.dart';
import 'workflows_screen.dart';

/// Root authenticated shell: top SOLAR Orbites header + scrollable tab view + sticky rounded floating 5-tab bar.
class MainShell extends StatefulWidget {
  const MainShell({super.key, this.initialTab = 0});

  final int initialTab;

  @override
  State<MainShell> createState() => _MainShellState();
}

class _MainShellState extends State<MainShell> {
  late int _tabIndex;

  @override
  void initState() {
    super.initState();
    _tabIndex = widget.initialTab;
  }

  void _selectTab(int idx) {
    if (_tabIndex == idx) return;
    setState(() => _tabIndex = idx);
  }

  @override
  Widget build(BuildContext context) {
    final state = AreaAppScope.of(context);
    final s = state.strings;
    final cs = context.cs;
    final unread = state.unreadNotificationCount;

    final tabTitles = [
      'SOLAR',
      s.navWorkflows,
      s.navServices,
      s.navActivity,
      s.navSettings,
    ];

    final pages = [
      HomeScreen(onOpenActivityTab: () => _selectTab(3)),
      const WorkflowsScreen(),
      const ServicesScreen(),
      const ActivityScreen(),
      const SettingsScreen(),
    ];

    return Scaffold(
      appBar: AppBar(
        automaticallyImplyLeading: false,
        titleSpacing: 20,
        title: Row(
          children: [
            SolarOrbitMark(
              color: cs.primary,
              size: 30,
              angleDegrees: state.reduceAnimations ? 0 : (_tabIndex * 12.0),
            ),
            const SizedBox(width: 12),
            Text(tabTitles[_tabIndex]),
          ],
        ),
        actions: [
          Padding(
            padding: const EdgeInsets.only(right: 12),
            child: Semantics(
              label: unread > 0
                  ? '${s.notificationsTitle} · $unread'
                  : s.notificationsTitle,
              button: true,
              child: IconButton(
                constraints: const BoxConstraints(minWidth: 48, minHeight: 48),
                onPressed: () {
                  Navigator.of(context).push(
                    MaterialPageRoute<void>(
                      builder: (_) => const NotificationsScreen(),
                    ),
                  );
                },
                icon: Stack(
                  clipBehavior: Clip.none,
                  children: [
                    Icon(Icons.notifications_none_rounded,
                        size: 24, color: cs.onSurface),
                    if (unread > 0)
                      Positioned(
                        right: -4,
                        top: -4,
                        child: Container(
                          width: 17,
                          height: 17,
                          alignment: Alignment.center,
                          decoration: BoxDecoration(
                            color: cs.error,
                            shape: BoxShape.circle,
                          ),
                          child: Text(
                            '$unread',
                            style: TextStyle(
                              fontSize: 10,
                              fontWeight: FontWeight.w700,
                              color: cs.onError,
                            ),
                          ),
                        ),
                      ),
                  ],
                ),
              ),
            ),
          ),
        ],
      ),
      body: Stack(
        children: [
          IndexedStack(index: _tabIndex, children: pages),
          Positioned(
            left: 0,
            right: 0,
            bottom: 0,
            child: SolarFloatingNavBar(
              currentIndex: _tabIndex,
              onSelect: _selectTab,
              strings: s,
            ),
          ),
        ],
      ),
    );
  }
}
