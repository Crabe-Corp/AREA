// ignore: unused_import
import 'package:intl/intl.dart' as intl;
import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for French (`fr`).
class AppLocalizationsFr extends AppLocalizations {
  AppLocalizationsFr([String locale = 'fr']) : super(locale);

  @override
  String get navHome => 'Accueil';

  @override
  String get navWorkflows => 'Workflows';

  @override
  String get navServices => 'Services';

  @override
  String get navActivity => 'Activité';

  @override
  String get navSettings => 'Réglages';

  @override
  String get serverTitle => 'Serveur d’application';

  @override
  String get serverSubtitle =>
      'Configurez l’adresse réseau de votre serveur AREA avant de vous authentifier. Modifiable à tout moment depuis les réglages.';

  @override
  String get serverUrlLabel => 'Adresse HTTP / HTTPS du serveur AREA';

  @override
  String get testConnection => 'Tester la connexion (/health & /about.json)';

  @override
  String get saveAndContinue => 'Enregistrer et continuer';

  @override
  String get presetEmulator => 'Émulateur · 10.0.2.2';

  @override
  String get presetLan => 'LAN local';

  @override
  String get presetProd => 'Production';

  @override
  String get serverReachable => 'Serveur AREA joint';

  @override
  String get serverOfflineDemo =>
      'Serveur local injoignable · mode démo disponible';

  @override
  String get loginTitle => 'Connexion';

  @override
  String get loginSubtitle =>
      'Accédez au suivi et à l’activation de vos workflows AREA.';

  @override
  String get emailLabel => 'Adresse e-mail';

  @override
  String get passwordLabel => 'Mot de passe';

  @override
  String get fullNameLabel => 'Nom complet';

  @override
  String get signIn => 'Se connecter';

  @override
  String get createAccount => 'Créer un compte';

  @override
  String get createMyAccount => 'Créer mon compte';

  @override
  String get noAccountYet => 'Pas encore de compte ? Créer un compte →';

  @override
  String get alreadyRegistered => 'Déjà inscrit ? Se connecter →';

  @override
  String get modify => 'Modifier';

  @override
  String get oidcDivider => 'SSO OPENID CONNECT (PKCE)';

  @override
  String get continueGithub => 'Continuer avec GitHub';

  @override
  String get continueGoogle => 'Continuer avec Google';

  @override
  String get pkceNote =>
      'Authentification via navigateur système + PKCE S256 (aucune WebView intégrée).';

  @override
  String get registerSubtitle =>
      'Créez votre compte local AREA. Un lien de confirmation à usage unique sera envoyé sur votre adresse e-mail.';

  @override
  String get rateLimitTitle => 'Trop de tentatives';

  @override
  String get rateLimitDesc =>
      'Veuillez patienter quelques instants avant de réessayer.';

  @override
  String get simulate429 => 'Simuler HTTP 429';

  @override
  String get demoQuickAccess => 'Accès rapide démo (sans serveur)';

  @override
  String get todayHeader => 'AUJOURD’HUI · 7 DÉC.';

  @override
  String get executionsWord => 'exécutions';

  @override
  String get myWorkflows => 'Mes workflows';

  @override
  String get recentActivity => 'Activité récente';

  @override
  String get seeAll => 'Voir tout →';

  @override
  String get activeLabel => 'Actif';

  @override
  String get pausedLabel => 'Pause';

  @override
  String get succeededLabel => 'Réussi';

  @override
  String get runningLabel => 'En cours';

  @override
  String get failedLabel => 'Erreur';

  @override
  String get noCondition => 'Sans condition';

  @override
  String get loadingTitle => 'Chargement des workflows';

  @override
  String get loadingSubtitle =>
      'Récupération des workflows et des dernières exécutions.';

  @override
  String get emptyTitle => 'Aucun workflow';

  @override
  String get emptySubtitle =>
      'Vos workflows apparaîtront ici. Créez-les et modifiez-les dans l’application web.';

  @override
  String get offlineTitle => 'Connexion impossible';

  @override
  String get offlineSubtitle =>
      'La connexion a été interrompue. Les workflows enregistrés restent consultables en lecture seule.';

  @override
  String get retry => 'Réessayer';

  @override
  String get searchWorkflowHint => 'Rechercher un workflow ou service…';

  @override
  String get webBuilderNotice =>
      'Création & édition des nœuds sur l’interface Web AREA.';

  @override
  String get filterAll => 'Tous';

  @override
  String get filterActive => 'Actifs';

  @override
  String get filterPaused => 'Pause';

  @override
  String get groupByService => 'Grouper par service';

  @override
  String get executionChainTitle => 'Chaîne d’exécution (lecture seule)';

  @override
  String get lastRun => 'Dernière exécution';

  @override
  String get fullHistory => 'Historique complet →';

  @override
  String get stepTraceTitle => 'Trace étape par étape (step_results)';

  @override
  String get pendingReviewHeader =>
      'VALIDATION EN ATTENTE (APPROBATION SUR WEB)';

  @override
  String get filterSucceeded => 'Réussis';

  @override
  String get filterErrors => 'Erreurs';

  @override
  String get servicesDiscoveryNote =>
      'Catalogue découvert dynamiquement depuis GET /about.json';

  @override
  String get connected => '✓ Connecté';

  @override
  String get connectCta => 'Connecter →';

  @override
  String get revokeDisconnect => 'Révoquer et déconnecter (DELETE /services)';

  @override
  String get discoveredCapabilities => 'Composants découverts (/about.json)';

  @override
  String get notificationsTitle => 'Notifications';

  @override
  String get markAllRead => 'Tout marquer lu';

  @override
  String get unreadFilter => 'Non lues';

  @override
  String get alertsFilter => 'Alertes';

  @override
  String get themeTitle => 'Thème d’affichage';

  @override
  String get planetThemeTitle => 'Thème planète (Couleur secondaire)';

  @override
  String get themeSystem => 'Système';

  @override
  String get themeLight => 'Clair';

  @override
  String get themeDark => 'Sombre';

  @override
  String get langTitle => 'Langue de l’application (FIN-04)';

  @override
  String get reduceMotionTitle => 'Réduire les animations orbitales';

  @override
  String get reduceMotionSubtitle => 'Transitions instantanées · WCAG 2.1 AA';

  @override
  String get logoutButton => 'Se déconnecter de cette session';
}
