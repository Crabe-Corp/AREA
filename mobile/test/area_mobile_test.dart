import 'package:area_mobile/app.dart';
import 'package:area_mobile/screens/login_screen.dart';
import 'package:area_mobile/theme/solar_theme.dart';
import 'package:area_mobile/widgets/compact_toggle.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('Server config navigates to Login and Demo mode opens MainShell',
      (WidgetTester tester) async {
    await tester.pumpWidget(const AreaApp());

    expect(find.text('Serveur d’application'), findsOneWidget);
    expect(find.text('Enregistrer et continuer'), findsOneWidget);
    expect(find.text('Mode démo (données mockées)'), findsOneWidget);

    await tester.tap(find.text('Enregistrer et continuer'));
    await tester.pumpAndSettle();

    expect(find.text('Connexion'), findsOneWidget);
    expect(find.text('Continuer avec GitHub'), findsOneWidget);

    await tester.tap(find.byType(BackButton));
    await tester.pumpAndSettle();

    await tester.tap(find.text('Mode démo (données mockées)'));
    await tester.pumpAndSettle();

    expect(find.text('Mes workflows'), findsOneWidget);
    await tester.scrollUntilVisible(
      find.text('Activité récente'),
      250,
      scrollable: find.byType(Scrollable).first,
    );
    expect(find.text('Activité récente'), findsOneWidget);
  });

  testWidgets('Floating 5-tab navigation switches across all main tabs',
      (WidgetTester tester) async {
    final state = AreaAppState(startAuthenticated: true);
    await tester.pumpWidget(AreaApp(initialState: state));

    expect(find.text('Mes workflows'), findsOneWidget);

    await tester.tap(find.text('Workflows'));
    await tester.pumpAndSettle();
    expect(
        find.text('Créez et modifiez vos workflows depuis l’application Web.'),
        findsOneWidget);

    await tester.tap(find.text('Services'));
    await tester.pumpAndSettle();
    expect(find.text('GitHub'), findsOneWidget);
    expect(find.text('Notion'), findsOneWidget);

    await tester.tap(find.text('Activité'));
    await tester.pumpAndSettle();
    expect(find.textContaining('VALIDATION EN ATTENTE'), findsOneWidget);

    await tester.tap(find.text('Réglages'));
    await tester.pumpAndSettle();
    expect(find.text('Grégoire Fageot'), findsOneWidget);
  });

  testWidgets(
      'CompactToggle toggles workflow active state and meets 48dp target',
      (WidgetTester tester) async {
    final state = AreaAppState(startAuthenticated: true);
    await tester.pumpWidget(AreaApp(initialState: state));

    final initialActive = state.activeWorkflowCount;
    final firstToggle = find.byType(CompactToggle).first;
    final size = tester.getSize(firstToggle);
    expect(size.width, greaterThanOrEqualTo(48));
    expect(size.height, greaterThanOrEqualTo(48));

    await tester.tap(firstToggle);
    await tester.pumpAndSettle();

    expect(state.activeWorkflowCount, initialActive - 1);
  });

  testWidgets('SEC-AUTH LoginScreen displays HTTP 429 Retry-After countdown',
      (WidgetTester tester) async {
    final state = AreaAppState(startAuthenticated: false);
    await tester.pumpWidget(
      AreaAppScope(
        state: state,
        child: const MaterialApp(
          home: LoginScreen(initialRetryAfterSeconds: 42),
        ),
      ),
    );

    expect(find.text('Trop de tentatives'), findsOneWidget);
    expect(find.text('Réessayer dans 42s'), findsOneWidget);
  });

  testWidgets('i18n switches live between FR and EN in Settings',
      (WidgetTester tester) async {
    final state = AreaAppState(startAuthenticated: true);
    await tester.pumpWidget(AreaApp(initialState: state));

    await tester.tap(find.text('Réglages'));
    await tester.pumpAndSettle();

    await tester.drag(find.byType(Scrollable).last, const Offset(0, -350));
    await tester.pumpAndSettle();
    await tester.tap(find.text('English (EN)'));
    await tester.pumpAndSettle();

    expect(find.text('Settings'), findsWidgets);
    await tester.scrollUntilVisible(
      find.text('Sign out of this session'),
      200,
      scrollable: find.byType(Scrollable).last,
    );
    expect(find.text('Sign out of this session'), findsOneWidget);
  });

  testWidgets('8 planet themes are selectable in Settings and update palette',
      (WidgetTester tester) async {
    final state = AreaAppState(startAuthenticated: true);
    await tester.pumpWidget(AreaApp(initialState: state));

    await tester.tap(find.text('Réglages'));
    await tester.pumpAndSettle();

    for (final name in [
      'Mercure',
      'Vénus',
      'Terre',
      'Mars',
      'Jupiter',
      'Saturne',
      'Uranus',
      'Neptune',
    ]) {
      expect(find.text(name), findsOneWidget);
    }

    await tester.tap(find.text('Mars'));
    await tester.pumpAndSettle();
    expect(state.palette, SolarPalette.mars);
  });

  testWidgets('WorkflowsScreen groups workflows by trigger service',
      (WidgetTester tester) async {
    final state = AreaAppState(startAuthenticated: true);
    await tester.pumpWidget(AreaApp(initialState: state));

    await tester.tap(find.text('Workflows'));
    await tester.pumpAndSettle();

    expect(find.text('Grouper par service'), findsOneWidget);
    expect(find.text('Jenkins'), findsOneWidget);
    expect(find.text('Google Workspace'), findsOneWidget);
    await tester.scrollUntilVisible(
      find.text('GitHub'),
      200,
      scrollable: find.byType(Scrollable).last,
    );
    expect(find.text('GitHub'), findsOneWidget);
  });
}
