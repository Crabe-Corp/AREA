import 'package:area_mobile/app.dart';
import 'package:area_mobile/screens/login_screen.dart';
import 'package:area_mobile/widgets/compact_toggle.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  testWidgets('Server config navigates to Login and signs into MainShell',
      (WidgetTester tester) async {
    await tester.pumpWidget(const AreaApp());

    expect(find.text('Serveur d’application'), findsOneWidget);
    expect(find.text('Enregistrer et continuer'), findsOneWidget);

    await tester.tap(find.text('Enregistrer et continuer'));
    await tester.pumpAndSettle();

    expect(find.text('Connexion'), findsOneWidget);
    expect(find.text('Continuer avec GitHub'), findsOneWidget);

    await tester.tap(find.text('Continuer avec GitHub'));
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
    expect(find.text('Création & édition des nœuds sur l’interface Web AREA.'),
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

  testWidgets('CompactToggle toggles workflow active state and meets 48dp target',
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

    expect(find.text('Trop de tentatives (HTTP 429)'), findsOneWidget);
    expect(find.text('Retry-After: 42s'), findsOneWidget);
  });

  testWidgets('i18n switches live between FR and EN in Settings',
      (WidgetTester tester) async {
    final state = AreaAppState(startAuthenticated: true);
    await tester.pumpWidget(AreaApp(initialState: state));

    await tester.tap(find.text('Réglages'));
    await tester.pumpAndSettle();

    await tester.tap(find.text('English (EN)'));
    await tester.pumpAndSettle();

    expect(find.text('Settings'), findsWidgets);
    expect(find.text('Sign out of this session'), findsOneWidget);
  });
}
