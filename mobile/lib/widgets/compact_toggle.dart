import 'package:flutter/material.dart';

import '../theme/solar_theme.dart';

/// Compact 40x22 visual toggle switch wrapped in a 48x48 WCAG 2.1 AA touch target.
class CompactToggle extends StatelessWidget {
  const CompactToggle({
    super.key,
    required this.value,
    required this.onChanged,
    required this.semanticLabel,
    this.enabled = true,
    this.reduceMotion = false,
  });

  final bool value;
  final ValueChanged<bool>? onChanged;
  final String semanticLabel;
  final bool enabled;
  final bool reduceMotion;

  @override
  Widget build(BuildContext context) {
    final cs = context.cs;
    final disableAnim =
        reduceMotion || (MediaQuery.maybeDisableAnimationsOf(context) ?? false);
    final duration = disableAnim
        ? Duration.zero
        : const Duration(milliseconds: 160);

    return Semantics(
      label: semanticLabel,
      toggled: value,
      enabled: enabled,
      button: true,
      child: InkResponse(
        onTap: enabled && onChanged != null ? () => onChanged!(!value) : null,
        radius: 24,
        child: SizedBox(
          width: 48,
          height: 48,
          child: Center(
            child: AnimatedContainer(
              duration: duration,
              curve: Curves.easeOutCubic,
              width: 40,
              height: 22,
              padding: const EdgeInsets.all(2.5),
              decoration: BoxDecoration(
                color: value ? cs.primary : cs.surface,
                borderRadius: BorderRadius.circular(11),
                border: value
                    ? null
                    : Border.all(color: cs.outline, width: 1.5),
              ),
              child: AnimatedAlign(
                duration: duration,
                curve: Curves.easeOutCubic,
                alignment:
                    value ? Alignment.centerRight : Alignment.centerLeft,
                child: Container(
                  width: 16,
                  height: 16,
                  decoration: BoxDecoration(
                    shape: BoxShape.circle,
                    color: value ? cs.onPrimary : cs.outline,
                  ),
                  child: value
                      ? Icon(
                          Icons.check_rounded,
                          size: 11,
                          color: cs.primary,
                        )
                      : null,
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }
}
