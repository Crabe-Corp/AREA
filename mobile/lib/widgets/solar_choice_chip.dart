import 'package:flutter/material.dart';

import '../theme/solar_theme.dart';

class SolarChoiceChip extends StatelessWidget {
  const SolarChoiceChip({
    super.key,
    required this.label,
    required this.selected,
    required this.onSelected,
    this.avatar,
    this.centerLabel = false,
  });

  final String label;
  final bool selected;
  final VoidCallback onSelected;
  final Widget? avatar;
  final bool centerLabel;

  @override
  Widget build(BuildContext context) {
    final cs = context.cs;
    final solar = context.solar;
    return ChoiceChip(
      avatar: avatar,
      label: centerLabel ? Center(child: Text(label)) : Text(label),
      selected: selected,
      showCheckmark: false,
      selectedColor: solar.accentContainer,
      backgroundColor: cs.surface,
      side: BorderSide(
        color: selected ? solar.accent : cs.outline.withValues(alpha: 0.25),
      ),
      labelStyle: TextStyle(
        fontSize: 12,
        fontWeight: selected ? FontWeight.w600 : FontWeight.w500,
        color: selected ? solar.accent : solar.secondaryText,
      ),
      onSelected: (_) => onSelected(),
    );
  }
}
