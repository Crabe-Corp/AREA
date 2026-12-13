// ignore: unused_import
import 'package:intl/intl.dart' as intl;
import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for English (`en`).
class AppLocalizationsEn extends AppLocalizations {
  AppLocalizationsEn([String locale = 'en']) : super(locale);

  @override
  String get navHome => 'Home';

  @override
  String get navWorkflows => 'Workflows';

  @override
  String get navServices => 'Services';

  @override
  String get navActivity => 'Activity';

  @override
  String get navSettings => 'Settings';

  @override
  String get serverTitle => 'Application server';

  @override
  String get serverSubtitle =>
      'Configure your AREA application server network address before signing in. Editable anytime in settings.';

  @override
  String get serverUrlLabel => 'AREA server HTTP / HTTPS address';

  @override
  String get testConnection => 'Test connection (/health & /about.json)';

  @override
  String get saveAndContinue => 'Save and continue';

  @override
  String get presetEmulator => 'Emulator · 10.0.2.2';

  @override
  String get presetLan => 'Local LAN';

  @override
  String get presetProd => 'Production';

  @override
  String get serverReachable => 'AREA server reachable';

  @override
  String get serverOfflineDemo =>
      'Local server unreachable · demo mode available';

  @override
  String get loginTitle => 'Sign in';

  @override
  String get loginSubtitle =>
      'Monitor and toggle your automated AREA workflows.';

  @override
  String get emailLabel => 'Email address';

  @override
  String get passwordLabel => 'Password';

  @override
  String get fullNameLabel => 'Full name';

  @override
  String get signIn => 'Sign in';

  @override
  String get createAccount => 'Create an account';

  @override
  String get createMyAccount => 'Create my account';

  @override
  String get noAccountYet => 'No account yet? Create one →';

  @override
  String get alreadyRegistered => 'Already registered? Sign in →';

  @override
  String get modify => 'Edit';

  @override
  String get oidcDivider => 'SSO OPENID CONNECT (PKCE)';

  @override
  String get continueGithub => 'Continue with GitHub';

  @override
  String get continueGoogle => 'Continue with Google';

  @override
  String get pkceNote =>
      'Authentication via system browser + PKCE S256 (no embedded WebView).';

  @override
  String get registerSubtitle =>
      'Create your local AREA account. A single-use confirmation link will be sent to your email address.';

  @override
  String get rateLimitTitle => 'Too many attempts';

  @override
  String get rateLimitDesc => 'Please wait a moment before trying again.';

  @override
  String get simulate429 => 'Simulate HTTP 429';

  @override
  String get demoQuickAccess => 'Quick demo access (offline)';

  @override
  String get todayHeader => 'TODAY · DEC 7';

  @override
  String get executionsWord => 'runs';

  @override
  String get myWorkflows => 'My workflows';

  @override
  String get recentActivity => 'Recent activity';

  @override
  String get seeAll => 'See all →';

  @override
  String get activeLabel => 'Active';

  @override
  String get pausedLabel => 'Paused';

  @override
  String get succeededLabel => 'Succeeded';

  @override
  String get runningLabel => 'Running';

  @override
  String get failedLabel => 'Failed';

  @override
  String get noCondition => 'No condition';

  @override
  String get loadingTitle => 'Loading workflows';

  @override
  String get loadingSubtitle => 'Retrieving your workflows and latest runs.';

  @override
  String get emptyTitle => 'No workflows yet';

  @override
  String get emptySubtitle =>
      'Your workflows will appear here. Create and edit them on the web app.';

  @override
  String get offlineTitle => 'Unable to connect';

  @override
  String get offlineSubtitle =>
      'Your connection was interrupted. Saved workflows remain available in read-only mode.';

  @override
  String get retry => 'Retry';

  @override
  String get searchWorkflowHint => 'Search a workflow or service…';

  @override
  String get webBuilderNotice =>
      'Node creation & editing happen in the AREA Web builder.';

  @override
  String get filterAll => 'All';

  @override
  String get filterActive => 'Active';

  @override
  String get filterPaused => 'Paused';

  @override
  String get groupByService => 'Group by service';

  @override
  String get executionChainTitle => 'Execution pipeline (read-only)';

  @override
  String get lastRun => 'Latest execution';

  @override
  String get fullHistory => 'Full history →';

  @override
  String get stepTraceTitle => 'Step-by-step trace (step_results)';

  @override
  String get pendingReviewHeader => 'PENDING REVIEW (APPROVAL ON WEB)';

  @override
  String get filterSucceeded => 'Succeeded';

  @override
  String get filterErrors => 'Errors';

  @override
  String get servicesDiscoveryNote =>
      'Catalog dynamically discovered from GET /about.json';

  @override
  String get connected => '✓ Connected';

  @override
  String get connectCta => 'Connect →';

  @override
  String get revokeDisconnect => 'Revoke & Disconnect (DELETE /services)';

  @override
  String get discoveredCapabilities => 'Discovered capabilities (/about.json)';

  @override
  String get notificationsTitle => 'Notifications';

  @override
  String get markAllRead => 'Mark all read';

  @override
  String get unreadFilter => 'Unread';

  @override
  String get alertsFilter => 'Alerts';

  @override
  String get themeTitle => 'Display theme';

  @override
  String get planetThemeTitle => 'Planet theme (Accent color)';

  @override
  String get themeSystem => 'System';

  @override
  String get themeLight => 'Light';

  @override
  String get themeDark => 'Dark';

  @override
  String get langTitle => 'App language (FIN-04)';

  @override
  String get reduceMotionTitle => 'Reduce orbital animations';

  @override
  String get reduceMotionSubtitle => 'Instant transitions · WCAG 2.1 AA';

  @override
  String get logoutButton => 'Sign out of this session';
}
