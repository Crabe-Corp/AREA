// PoC : page d'accueil "neuille" en Flutter (un seul fichier).
// Usage : flutter create poc && remplacer lib/main.dart par ce fichier && flutter run

import 'package:flutter/material.dart';

void main() => runApp(const NeuilleApp());

class AppColors {
  static const bg = Color(0xFFF7F5EF);
  static const ink = Color(0xFF2A2340);
  static const muted = Color(0xFF6B6778);
  static const purple = Color(0xFF6D3FC8);
  static const lavender = Color(0xFFE8DEF8);
  static const greenBg = Color(0xFFDCEBDC);
  static const greenInk = Color(0xFF2F6B3A);
  static const orangeBg = Color(0xFFFBE3D0);
  static const orangeInk = Color(0xFF8A4B1F);
}

class NeuilleApp extends StatelessWidget {
  const NeuilleApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'neuille',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        useMaterial3: true,
        scaffoldBackgroundColor: AppColors.bg,
        colorScheme: ColorScheme.fromSeed(seedColor: AppColors.purple),
        navigationBarTheme: NavigationBarThemeData(
          backgroundColor: AppColors.bg,
          indicatorColor: AppColors.lavender,
          indicatorShape: const StadiumBorder(),
          labelTextStyle: WidgetStateProperty.resolveWith((states) {
            final selected = states.contains(WidgetState.selected);
            return TextStyle(
              fontSize: 12,
              fontWeight: selected ? FontWeight.w700 : FontWeight.w500,
              color: selected ? AppColors.purple : AppColors.muted,
            );
          }),
        ),
      ),
      home: const HomePage(),
    );
  }
}

class Routine {
  Routine({
    required this.title,
    required this.trigger,
    required this.action,
    required this.icon,
    required this.iconBg,
    required this.iconColor,
    this.enabled = true,
  });

  final String title;
  final String trigger;
  final String action;
  final IconData icon;
  final Color iconBg;
  final Color iconColor;
  bool enabled;
}

class HomePage extends StatefulWidget {
  const HomePage({super.key});

  @override
  State<HomePage> createState() => _HomePageState();
}

class _HomePageState extends State<HomePage> {
  int _tab = 0;

  final List<Routine> _routines = [
    Routine(
      title: 'Retour à la maison',
      trigger: "Quand j'arrive chez moi",
      action: 'Allumer les lumières',
      icon: Icons.location_on_outlined,
      iconBg: AppColors.orangeBg,
      iconColor: AppColors.orangeInk,
    ),
    Routine(
      title: 'Factures bien rangées',
      trigger: 'Quand une facture arrive',
      action: "L'enregistrer dans Drive",
      icon: Icons.mail_outline,
      iconBg: AppColors.lavender,
      iconColor: AppColors.purple,
    ),
  ];

  int get _activeCount => _routines.where((r) => r.enabled).length;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.fromLTRB(24, 16, 24, 24),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              _header(),
              const SizedBox(height: 28),
              _hero(),
              const SizedBox(height: 20),
              _createCard(),
              const SizedBox(height: 28),
              _routinesHeader(),
              const SizedBox(height: 14),
              for (final r in _routines) ...[
                _routineCard(r),
                const SizedBox(height: 12),
              ],
              const SizedBox(height: 16),
              _recentActivity(),
            ],
          ),
        ),
      ),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _tab,
        onDestinationSelected: (i) => setState(() => _tab = i),
        destinations: const [
          NavigationDestination(
            icon: Icon(Icons.home_outlined),
            selectedIcon: Icon(Icons.home, color: AppColors.purple),
            label: 'Accueil',
          ),
          NavigationDestination(
            icon: Icon(Icons.account_tree_outlined),
            selectedIcon: Icon(Icons.account_tree, color: AppColors.purple),
            label: 'Routines',
          ),
          NavigationDestination(
            icon: Icon(Icons.explore_outlined),
            selectedIcon: Icon(Icons.explore, color: AppColors.purple),
            label: 'Explorer',
          ),
          NavigationDestination(
            icon: Icon(Icons.grid_view_outlined),
            selectedIcon: Icon(Icons.grid_view, color: AppColors.purple),
            label: 'Services',
          ),
        ],
      ),
    );
  }

  Widget _header() {
    return Row(
      mainAxisAlignment: MainAxisAlignment.spaceBetween,
      children: [
        Semantics(
          header: true,
          child: const Text(
            'neuille',
            style: TextStyle(
              fontSize: 32,
              fontWeight: FontWeight.w800,
              letterSpacing: -1,
              color: AppColors.ink,
            ),
          ),
        ),
        Material(
          color: Colors.white,
          shape: const CircleBorder(),
          child: IconButton(
            tooltip: 'Notifications',
            iconSize: 24,
            constraints: const BoxConstraints(minWidth: 48, minHeight: 48),
            onPressed: () {},
            icon: const Icon(Icons.notifications_none, color: AppColors.ink),
          ),
        ),
      ],
    );
  }

  Widget _hero() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: const [
        Text(
          'Moins de tâches.\nPlus de temps.',
          style: TextStyle(
            fontSize: 34,
            height: 1.15,
            fontWeight: FontWeight.w800,
            color: AppColors.ink,
          ),
        ),
        SizedBox(height: 8),
        Text(
          'Bonjour Alex, tes routines prennent le relais.',
          style: TextStyle(fontSize: 14, color: AppColors.muted),
        ),
      ],
    );
  }

  Widget _createCard() {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(20),
      decoration: BoxDecoration(
        color: AppColors.lavender,
        borderRadius: BorderRadius.circular(24),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          const Text(
            'Et si ça se faisait tout seul ?',
            style: TextStyle(
              fontSize: 20,
              fontWeight: FontWeight.w700,
              color: AppColors.ink,
            ),
          ),
          const SizedBox(height: 4),
          const Text(
            'Relie un déclencheur à une action.',
            style: TextStyle(fontSize: 14, color: AppColors.muted),
          ),
          const SizedBox(height: 16),
          SizedBox(
            width: double.infinity,
            height: 52,
            child: FilledButton.icon(
              onPressed: () {},
              style: FilledButton.styleFrom(
                backgroundColor: AppColors.purple,
                foregroundColor: Colors.white,
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(14),
                ),
                textStyle: const TextStyle(
                  fontSize: 16,
                  fontWeight: FontWeight.w600,
                ),
              ),
              icon: const Icon(Icons.add),
              label: const Text('Créer une routine'),
            ),
          ),
        ],
      ),
    );
  }

  Widget _routinesHeader() {
    return Row(
      mainAxisAlignment: MainAxisAlignment.spaceBetween,
      children: [
        Semantics(
          header: true,
          child: const Text(
            'Mes routines',
            style: TextStyle(
              fontSize: 22,
              fontWeight: FontWeight.w700,
              color: AppColors.ink,
            ),
          ),
        ),
        Container(
          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 6),
          decoration: BoxDecoration(
            color: AppColors.greenBg,
            borderRadius: BorderRadius.circular(20),
          ),
          child: Text(
            '$_activeCount actives',
            style: const TextStyle(
              fontSize: 13,
              fontWeight: FontWeight.w600,
              color: AppColors.greenInk,
            ),
          ),
        ),
      ],
    );
  }

  Widget _routineCard(Routine r) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(24),
      ),
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Container(
            width: 44,
            height: 44,
            decoration: BoxDecoration(
              color: r.iconBg,
              borderRadius: BorderRadius.circular(12),
            ),
            child: Icon(r.icon, color: r.iconColor),
          ),
          const SizedBox(width: 14),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  r.title,
                  style: const TextStyle(
                    fontSize: 16,
                    fontWeight: FontWeight.w700,
                    color: AppColors.ink,
                  ),
                ),
                const SizedBox(height: 2),
                Text(
                  r.trigger,
                  style: const TextStyle(fontSize: 13, color: AppColors.muted),
                ),
                const SizedBox(height: 10),
                Row(
                  children: [
                    const Icon(
                      Icons.arrow_forward,
                      size: 16,
                      color: AppColors.purple,
                    ),
                    const SizedBox(width: 6),
                    Flexible(
                      child: Text(
                        r.action,
                        style: const TextStyle(
                          fontSize: 13,
                          fontWeight: FontWeight.w600,
                          color: AppColors.ink,
                        ),
                      ),
                    ),
                  ],
                ),
              ],
            ),
          ),
          Semantics(
            label: 'Activer la routine ${r.title}',
            child: Switch(
              value: r.enabled,
              onChanged: (v) => setState(() => r.enabled = v),
              activeTrackColor: AppColors.purple,
              activeThumbColor: Colors.white,
            ),
          ),
        ],
      ),
    );
  }

  Widget _recentActivity() {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Semantics(
          header: true,
          child: const Text(
            'Pendant ce temps...',
            style: TextStyle(
              fontSize: 18,
              fontWeight: FontWeight.w700,
              color: AppColors.ink,
            ),
          ),
        ),
        const SizedBox(height: 12),
        Row(
          children: [
            Container(
              width: 36,
              height: 36,
              decoration: const BoxDecoration(
                color: AppColors.greenBg,
                shape: BoxShape.circle,
              ),
              child: const Icon(Icons.check, size: 20, color: AppColors.greenInk),
            ),
            const SizedBox(width: 12),
            const Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(
                    'Une facture rangée dans Drive',
                    style: TextStyle(
                      fontSize: 14,
                      fontWeight: FontWeight.w600,
                      color: AppColors.ink,
                    ),
                  ),
                  SizedBox(height: 2),
                  Text(
                    "Il y a 12 min · Tout s'est bien passé",
                    style: TextStyle(fontSize: 12, color: AppColors.muted),
                  ),
                ],
              ),
            ),
          ],
        ),
      ],
    );
  }
}
