/// Bilingual FR / EN localization table (FIN-04) covering 100% of the mobile flow.
class AppStrings {
  const AppStrings(this.locale);

  final String locale;

  bool get isFr => locale == 'fr';

  // Navigation
  String get navHome => isFr ? 'Accueil' : 'Home';
  String get navWorkflows => 'Workflows';
  String get navServices => 'Services';
  String get navActivity => isFr ? 'Activité' : 'Activity';
  String get navSettings => isFr ? 'Réglages' : 'Settings';

  // Server config
  String get serverTitle => isFr ? 'Serveur d’application' : 'Application server';
  String get serverSubtitle => isFr
      ? 'Configurez l’adresse réseau de votre serveur AREA avant de vous authentifier. Modifiable à tout moment depuis les réglages.'
      : 'Configure your AREA application server network address before signing in. Editable anytime in settings.';
  String get serverUrlLabel => isFr
      ? 'Adresse HTTP / HTTPS du serveur AREA'
      : 'AREA server HTTP / HTTPS address';
  String get testConnection => isFr
      ? 'Tester la connexion (/health & /about.json)'
      : 'Test connection (/health & /about.json)';
  String get saveAndContinue =>
      isFr ? 'Enregistrer et continuer' : 'Save and continue';
  String get presetEmulator =>
      isFr ? 'Émulateur · 10.0.2.2' : 'Emulator · 10.0.2.2';
  String get presetLan => isFr ? 'LAN local' : 'Local LAN';
  String get presetProd => 'Production';
  String get serverReachable =>
      isFr ? 'Serveur AREA joint' : 'AREA server reachable';
  String get serverOfflineDemo => isFr
      ? 'Serveur local injoignable · mode démo disponible'
      : 'Local server unreachable · demo mode available';

  // Auth
  String get loginTitle => isFr ? 'Connexion' : 'Sign in';
  String get loginSubtitle => isFr
      ? 'Accédez au suivi et à l’activation de vos workflows AREA.'
      : 'Monitor and toggle your automated AREA workflows.';
  String get emailLabel => isFr ? 'Adresse e-mail' : 'Email address';
  String get passwordLabel => isFr ? 'Mot de passe' : 'Password';
  String get fullNameLabel => isFr ? 'Nom complet' : 'Full name';
  String get signIn => isFr ? 'Se connecter' : 'Sign in';
  String get createAccount => isFr ? 'Créer un compte' : 'Create an account';
  String get createMyAccount => isFr ? 'Créer mon compte' : 'Create my account';
  String get noAccountYet => isFr
      ? 'Pas encore de compte ? Créer un compte →'
      : 'No account yet? Create one →';
  String get alreadyRegistered =>
      isFr ? 'Déjà inscrit ? Se connecter →' : 'Already registered? Sign in →';
  String get modify => isFr ? 'Modifier' : 'Edit';
  String get oidcDivider => 'SSO OPENID CONNECT (PKCE)';
  String get continueGithub =>
      isFr ? 'Continuer avec GitHub' : 'Continue with GitHub';
  String get continueGoogle =>
      isFr ? 'Continuer avec Google' : 'Continue with Google';
  String get pkceNote => isFr
      ? 'Authentification via navigateur système + PKCE S256 (aucune WebView intégrée).'
      : 'Authentication via system browser + PKCE S256 (no embedded WebView).';
  String get registerSubtitle => isFr
      ? 'Créez votre compte local AREA. Un lien de confirmation à usage unique sera envoyé sur votre adresse e-mail.'
      : 'Create your local AREA account. A single-use confirmation link will be sent to your email address.';
  String get rateLimitTitle =>
      isFr ? 'Trop de tentatives (HTTP 429)' : 'Too many attempts (HTTP 429)';
  String get rateLimitDesc => isFr
      ? 'La connexion est temporairement limitée contre le brute-force. Votre compte n’est jamais bloqué définitivement.'
      : 'Login is temporarily throttled to prevent brute-force abuse. Your account is never permanently locked.';
  String get simulate429 => isFr ? 'Simuler HTTP 429' : 'Simulate HTTP 429';
  String get demoQuickAccess =>
      isFr ? 'Accès rapide démo (sans serveur)' : 'Quick demo access (offline)';

  // Home
  String get todayHeader =>
      isFr ? 'AUJOURD’HUI · 7 DÉC.' : 'TODAY · DEC 7';
  String get executionsWord => isFr ? 'exécutions' : 'runs';
  String get myWorkflows => isFr ? 'Mes workflows' : 'My workflows';
  String get recentActivity => isFr ? 'Activité récente' : 'Recent activity';
  String get seeAll => isFr ? 'Voir tout →' : 'See all →';
  String get activeLabel => isFr ? 'Actif' : 'Active';
  String get pausedLabel => isFr ? 'Pause' : 'Paused';
  String get succeededLabel => isFr ? 'Réussi' : 'Succeeded';
  String get runningLabel => isFr ? 'En cours' : 'Running';
  String get failedLabel => isFr ? 'Erreur' : 'Failed';
  String get noCondition => isFr ? 'Sans condition' : 'No condition';

  // States
  String get loadingTitle =>
      isFr ? 'Chargement des workflows' : 'Loading workflows';
  String get loadingSubtitle => isFr
      ? 'Récupération des workflows et des dernières exécutions.'
      : 'Retrieving your workflows and latest runs.';
  String get emptyTitle => isFr ? 'Aucun workflow' : 'No workflows yet';
  String get emptySubtitle => isFr
      ? 'Vos workflows apparaîtront ici. Créez-les et modifiez-les dans l’application web.'
      : 'Your workflows will appear here. Create and edit them on the web app.';
  String get offlineTitle =>
      isFr ? 'Connexion impossible' : 'Unable to connect';
  String get offlineSubtitle => isFr
      ? 'La connexion a été interrompue. Les workflows enregistrés restent consultables en lecture seule.'
      : 'Your connection was interrupted. Saved workflows remain available in read-only mode.';
  String get retry => isFr ? 'Réessayer' : 'Retry';

  // Workflows & Details
  String get searchWorkflowHint => isFr
      ? 'Rechercher un workflow ou service…'
      : 'Search a workflow or service…';
  String get webBuilderNotice => isFr
      ? 'Création & édition des nœuds sur l’interface Web AREA.'
      : 'Node creation & editing happen in the AREA Web builder.';
  String get filterAll => isFr ? 'Tous' : 'All';
  String get filterActive => isFr ? 'Actifs' : 'Active';
  String get filterPaused => isFr ? 'Pause' : 'Paused';
  String get groupByService =>
      isFr ? 'Grouper par service' : 'Group by service';
  String get executionChainTitle => isFr
      ? 'Chaîne d’exécution (lecture seule)'
      : 'Execution pipeline (read-only)';
  String get lastRun => isFr ? 'Dernière exécution' : 'Latest execution';
  String get fullHistory =>
      isFr ? 'Historique complet →' : 'Full history →';
  String get stepTraceTitle => isFr
      ? 'Trace étape par étape (step_results)'
      : 'Step-by-step trace (step_results)';

  // Activity
  String get pendingReviewHeader => isFr
      ? 'VALIDATION EN ATTENTE (APPROBATION SUR WEB)'
      : 'PENDING REVIEW (APPROVAL ON WEB)';
  String get filterSucceeded => isFr ? 'Réussis' : 'Succeeded';
  String get filterErrors => isFr ? 'Erreurs' : 'Errors';

  // Services
  String get servicesDiscoveryNote => isFr
      ? 'Catalogue découvert dynamiquement depuis GET /about.json'
      : 'Catalog dynamically discovered from GET /about.json';
  String get connected => isFr ? '✓ Connecté' : '✓ Connected';
  String get connectCta => isFr ? 'Connecter →' : 'Connect →';
  String get revokeDisconnect => isFr
      ? 'Révoquer et déconnecter (DELETE /services)'
      : 'Revoke & Disconnect (DELETE /services)';
  String get discoveredCapabilities => isFr
      ? 'Composants découverts (/about.json)'
      : 'Discovered capabilities (/about.json)';

  // Notifications
  String get notificationsTitle => 'Notifications';
  String get markAllRead => isFr ? 'Tout marquer lu' : 'Mark all read';
  String get unreadFilter => isFr ? 'Non lues' : 'Unread';
  String get alertsFilter => isFr ? 'Alertes' : 'Alerts';

  // Settings
  String get themeTitle => isFr ? 'Thème d’affichage' : 'Display theme';
  String get planetThemeTitle =>
      isFr ? 'Thème planète (Couleur secondaire)' : 'Planet theme (Accent color)';
  String get themeSystem => isFr ? 'Système' : 'System';
  String get themeLight => isFr ? 'Clair' : 'Light';
  String get themeDark => isFr ? 'Sombre' : 'Dark';
  String get langTitle =>
      isFr ? 'Langue de l’application (FIN-04)' : 'App language (FIN-04)';
  String get reduceMotionTitle => isFr
      ? 'Réduire les animations orbitales'
      : 'Reduce orbital animations';
  String get reduceMotionSubtitle => isFr
      ? 'Transitions instantanées · WCAG 2.1 AA'
      : 'Instant transitions · WCAG 2.1 AA';
  String get logoutButton => isFr
      ? 'Se déconnecter de cette session'
      : 'Sign out of this session';
}
