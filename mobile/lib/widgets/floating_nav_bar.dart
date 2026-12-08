import 'package:flutter/material.dart';

import '../l10n/app_strings.dart';
import '../theme/solar_theme.dart';

/// Sticky floating rounded navigation bar (cornerRadius: 18 dp, 5 WCAG AA tabs).
class SolarFloatingNavBar extends StatelessWidget {
  const SolarFloatingNavBar({
    super.key,
    required this.currentIndex,
    required this.onSelect,
    required this.strings,
  });

  final int currentIndex;
  final ValueChanged<int> onSelect;
  final AppStrings strings;

  @override
  Widget build(BuildContext context) {
    final cs = context.cs;
    final solar = context.solar;
    final isDark = Theme.of(context).brightness == Brightness.dark;

    final tabs = [
      (Icons.home_outlined, Icons.home_rounded, strings.navHome),
      (
        Icons.account_tree_outlined,
        Icons.account_tree_rounded,
        strings.navWorkflows
      ),
      (Icons.grid_view_outlined, Icons.grid_view_rounded, strings.navServices),
      (Icons.show_chart_rounded, Icons.show_chart_rounded, strings.navActivity),
      (Icons.settings_outlined, Icons.settings_rounded, strings.navSettings),
    ];

    return SafeArea(
      top: false,
      child: Padding(
        padding: const EdgeInsets.fromLTRB(16, 0, 16, 12),
        child: Container(
          height: 66,
          padding: const EdgeInsets.symmetric(horizontal: 6, vertical: 4),
          decoration: BoxDecoration(
            color: cs.surface,
            borderRadius: BorderRadius.circular(SolarTheme.navRadius),
            border: Border.all(
              color: cs.outline.withValues(alpha: isDark ? 0.45 : 0.35),
              width: 1,
            ),
            boxShadow: [
              BoxShadow(
                color: cs.shadow,
                blurRadius: 18,
                offset: const Offset(0, 6),
              ),
            ],
          ),
          child: Row(
            children: List.generate(tabs.length, (index) {
              final (iconOff, iconOn, label) = tabs[index];
              final selected = index == currentIndex;
              return Expanded(
                child: Semantics(
                  label: label,
                  selected: selected,
                  button: true,
                  child: InkWell(
                    borderRadius: BorderRadius.circular(14),
                    onTap: () => onSelect(index),
                    child: Column(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: [
                        AnimatedContainer(
                          duration: const Duration(milliseconds: 160),
                          curve: Curves.easeOutCubic,
                          width: 46,
                          height: 28,
                          decoration: BoxDecoration(
                            color: selected
                                ? solar.accentContainer
                                : Colors.transparent,
                            borderRadius: BorderRadius.circular(10),
                          ),
                          child: Icon(
                            selected ? iconOn : iconOff,
                            size: 20,
                            color:
                                selected ? solar.accent : cs.onSurfaceVariant,
                          ),
                        ),
                        const SizedBox(height: 3),
                        Text(
                          label,
                          maxLines: 1,
                          overflow: TextOverflow.ellipsis,
                          style: TextStyle(
                            fontSize: 11,
                            height: 1.2,
                            fontWeight:
                                selected ? FontWeight.w700 : FontWeight.w500,
                            color:
                                selected ? solar.accent : cs.onSurfaceVariant,
                          ),
                        ),
                      ],
                    ),
                  ),
                ),
              );
            }),
          ),
        ),
      ),
    );
  }
}
