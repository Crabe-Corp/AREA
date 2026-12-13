import 'package:flutter/widgets.dart';

import 'app_localizations.dart';

class AppStrings {
  AppStrings(this.locale) : _l10n = lookupAppLocalizations(Locale(locale));

  final String locale;
  final AppLocalizations _l10n;

  bool get isFr => locale == 'fr';

  String get navHome => _l10n.navHome;
  String get navWorkflows => _l10n.navWorkflows;
  String get navServices => _l10n.navServices;
  String get navActivity => _l10n.navActivity;
  String get navSettings => _l10n.navSettings;

  String get serverTitle => _l10n.serverTitle;
  String get serverSubtitle => _l10n.serverSubtitle;
  String get serverUrlLabel => _l10n.serverUrlLabel;
  String get testConnection => _l10n.testConnection;
  String get saveAndContinue => _l10n.saveAndContinue;
  String get presetEmulator => _l10n.presetEmulator;
  String get presetLan => _l10n.presetLan;
  String get presetProd => _l10n.presetProd;
  String get serverReachable => _l10n.serverReachable;
  String get serverOfflineDemo => _l10n.serverOfflineDemo;

  String get loginTitle => _l10n.loginTitle;
  String get loginSubtitle => _l10n.loginSubtitle;
  String get emailLabel => _l10n.emailLabel;
  String get passwordLabel => _l10n.passwordLabel;
  String get fullNameLabel => _l10n.fullNameLabel;
  String get signIn => _l10n.signIn;
  String get createAccount => _l10n.createAccount;
  String get createMyAccount => _l10n.createMyAccount;
  String get noAccountYet => _l10n.noAccountYet;
  String get alreadyRegistered => _l10n.alreadyRegistered;
  String get modify => _l10n.modify;
  String get oidcDivider => _l10n.oidcDivider;
  String get continueGithub => _l10n.continueGithub;
  String get continueGoogle => _l10n.continueGoogle;
  String get pkceNote => _l10n.pkceNote;
  String get registerSubtitle => _l10n.registerSubtitle;
  String get rateLimitTitle => _l10n.rateLimitTitle;
  String get rateLimitDesc => _l10n.rateLimitDesc;
  String get simulate429 => _l10n.simulate429;
  String get demoQuickAccess => _l10n.demoQuickAccess;

  String get todayHeader => _l10n.todayHeader;
  String get executionsWord => _l10n.executionsWord;
  String get myWorkflows => _l10n.myWorkflows;
  String get recentActivity => _l10n.recentActivity;
  String get seeAll => _l10n.seeAll;
  String get activeLabel => _l10n.activeLabel;
  String get pausedLabel => _l10n.pausedLabel;
  String get succeededLabel => _l10n.succeededLabel;
  String get runningLabel => _l10n.runningLabel;
  String get failedLabel => _l10n.failedLabel;
  String get noCondition => _l10n.noCondition;

  String get loadingTitle => _l10n.loadingTitle;
  String get loadingSubtitle => _l10n.loadingSubtitle;
  String get emptyTitle => _l10n.emptyTitle;
  String get emptySubtitle => _l10n.emptySubtitle;
  String get offlineTitle => _l10n.offlineTitle;
  String get offlineSubtitle => _l10n.offlineSubtitle;
  String get retry => _l10n.retry;

  String get searchWorkflowHint => _l10n.searchWorkflowHint;
  String get webBuilderNotice => _l10n.webBuilderNotice;
  String get filterAll => _l10n.filterAll;
  String get filterActive => _l10n.filterActive;
  String get filterPaused => _l10n.filterPaused;
  String get groupByService => _l10n.groupByService;
  String get executionChainTitle => _l10n.executionChainTitle;
  String get lastRun => _l10n.lastRun;
  String get fullHistory => _l10n.fullHistory;
  String get stepTraceTitle => _l10n.stepTraceTitle;

  String get pendingReviewHeader => _l10n.pendingReviewHeader;
  String get filterSucceeded => _l10n.filterSucceeded;
  String get filterErrors => _l10n.filterErrors;

  String get servicesDiscoveryNote => _l10n.servicesDiscoveryNote;
  String get connected => _l10n.connected;
  String get connectCta => _l10n.connectCta;
  String get revokeDisconnect => _l10n.revokeDisconnect;
  String get discoveredCapabilities => _l10n.discoveredCapabilities;

  String get notificationsTitle => _l10n.notificationsTitle;
  String get markAllRead => _l10n.markAllRead;
  String get unreadFilter => _l10n.unreadFilter;
  String get alertsFilter => _l10n.alertsFilter;

  String get themeTitle => _l10n.themeTitle;
  String get planetThemeTitle => _l10n.planetThemeTitle;
  String get themeSystem => _l10n.themeSystem;
  String get themeLight => _l10n.themeLight;
  String get themeDark => _l10n.themeDark;
  String get langTitle => _l10n.langTitle;
  String get reduceMotionTitle => _l10n.reduceMotionTitle;
  String get reduceMotionSubtitle => _l10n.reduceMotionSubtitle;
  String get logoutButton => _l10n.logoutButton;
}
