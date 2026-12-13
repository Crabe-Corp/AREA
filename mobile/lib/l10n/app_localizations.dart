import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:intl/intl.dart' as intl;

import 'app_localizations_en.dart';
import 'app_localizations_fr.dart';

// ignore_for_file: type=lint

/// Callers can lookup localized strings with an instance of AppLocalizations
/// returned by `AppLocalizations.of(context)`.
///
/// Applications need to include `AppLocalizations.delegate()` in their app's
/// `localizationDelegates` list, and the locales they support in the app's
/// `supportedLocales` list. For example:
///
/// ```dart
/// import 'l10n/app_localizations.dart';
///
/// return MaterialApp(
///   localizationsDelegates: AppLocalizations.localizationsDelegates,
///   supportedLocales: AppLocalizations.supportedLocales,
///   home: MyApplicationHome(),
/// );
/// ```
///
/// ## Update pubspec.yaml
///
/// Please make sure to update your pubspec.yaml to include the following
/// packages:
///
/// ```yaml
/// dependencies:
///   # Internationalization support.
///   flutter_localizations:
///     sdk: flutter
///   intl: any # Use the pinned version from flutter_localizations
///
///   # Rest of dependencies
/// ```
///
/// ## iOS Applications
///
/// iOS applications define key application metadata, including supported
/// locales, in an Info.plist file that is built into the application bundle.
/// To configure the locales supported by your app, you’ll need to edit this
/// file.
///
/// First, open your project’s ios/Runner.xcworkspace Xcode workspace file.
/// Then, in the Project Navigator, open the Info.plist file under the Runner
/// project’s Runner folder.
///
/// Next, select the Information Property List item, select Add Item from the
/// Editor menu, then select Localizations from the pop-up menu.
///
/// Select and expand the newly-created Localizations item then, for each
/// locale your application supports, add a new item and select the locale
/// you wish to add from the pop-up menu in the Value field. This list should
/// be consistent with the languages listed in the AppLocalizations.supportedLocales
/// property.
abstract class AppLocalizations {
  AppLocalizations(String locale)
      : localeName = intl.Intl.canonicalizedLocale(locale.toString());

  final String localeName;

  static AppLocalizations? of(BuildContext context) {
    return Localizations.of<AppLocalizations>(context, AppLocalizations);
  }

  static const LocalizationsDelegate<AppLocalizations> delegate =
      _AppLocalizationsDelegate();

  /// A list of this localizations delegate along with the default localizations
  /// delegates.
  ///
  /// Returns a list of localizations delegates containing this delegate along with
  /// GlobalMaterialLocalizations.delegate, GlobalCupertinoLocalizations.delegate,
  /// and GlobalWidgetsLocalizations.delegate.
  ///
  /// Additional delegates can be added by appending to this list in
  /// MaterialApp. This list does not have to be used at all if a custom list
  /// of delegates is preferred or required.
  static const List<LocalizationsDelegate<dynamic>> localizationsDelegates =
      <LocalizationsDelegate<dynamic>>[
    delegate,
    GlobalMaterialLocalizations.delegate,
    GlobalCupertinoLocalizations.delegate,
    GlobalWidgetsLocalizations.delegate,
  ];

  /// A list of this localizations delegate's supported locales.
  static const List<Locale> supportedLocales = <Locale>[
    Locale('en'),
    Locale('fr')
  ];

  /// No description provided for @navHome.
  ///
  /// In en, this message translates to:
  /// **'Home'**
  String get navHome;

  /// No description provided for @navWorkflows.
  ///
  /// In en, this message translates to:
  /// **'Workflows'**
  String get navWorkflows;

  /// No description provided for @navServices.
  ///
  /// In en, this message translates to:
  /// **'Services'**
  String get navServices;

  /// No description provided for @navActivity.
  ///
  /// In en, this message translates to:
  /// **'Activity'**
  String get navActivity;

  /// No description provided for @navSettings.
  ///
  /// In en, this message translates to:
  /// **'Settings'**
  String get navSettings;

  /// No description provided for @serverTitle.
  ///
  /// In en, this message translates to:
  /// **'Application server'**
  String get serverTitle;

  /// No description provided for @serverSubtitle.
  ///
  /// In en, this message translates to:
  /// **'Configure your AREA application server network address before signing in. Editable anytime in settings.'**
  String get serverSubtitle;

  /// No description provided for @serverUrlLabel.
  ///
  /// In en, this message translates to:
  /// **'AREA server HTTP / HTTPS address'**
  String get serverUrlLabel;

  /// No description provided for @testConnection.
  ///
  /// In en, this message translates to:
  /// **'Test connection (/health & /about.json)'**
  String get testConnection;

  /// No description provided for @saveAndContinue.
  ///
  /// In en, this message translates to:
  /// **'Save and continue'**
  String get saveAndContinue;

  /// No description provided for @presetEmulator.
  ///
  /// In en, this message translates to:
  /// **'Emulator · 10.0.2.2'**
  String get presetEmulator;

  /// No description provided for @presetLan.
  ///
  /// In en, this message translates to:
  /// **'Local LAN'**
  String get presetLan;

  /// No description provided for @presetProd.
  ///
  /// In en, this message translates to:
  /// **'Production'**
  String get presetProd;

  /// No description provided for @serverReachable.
  ///
  /// In en, this message translates to:
  /// **'AREA server reachable'**
  String get serverReachable;

  /// No description provided for @serverOfflineDemo.
  ///
  /// In en, this message translates to:
  /// **'Local server unreachable · demo mode available'**
  String get serverOfflineDemo;

  /// No description provided for @loginTitle.
  ///
  /// In en, this message translates to:
  /// **'Sign in'**
  String get loginTitle;

  /// No description provided for @loginSubtitle.
  ///
  /// In en, this message translates to:
  /// **'Monitor and toggle your automated AREA workflows.'**
  String get loginSubtitle;

  /// No description provided for @emailLabel.
  ///
  /// In en, this message translates to:
  /// **'Email address'**
  String get emailLabel;

  /// No description provided for @passwordLabel.
  ///
  /// In en, this message translates to:
  /// **'Password'**
  String get passwordLabel;

  /// No description provided for @fullNameLabel.
  ///
  /// In en, this message translates to:
  /// **'Full name'**
  String get fullNameLabel;

  /// No description provided for @signIn.
  ///
  /// In en, this message translates to:
  /// **'Sign in'**
  String get signIn;

  /// No description provided for @createAccount.
  ///
  /// In en, this message translates to:
  /// **'Create an account'**
  String get createAccount;

  /// No description provided for @createMyAccount.
  ///
  /// In en, this message translates to:
  /// **'Create my account'**
  String get createMyAccount;

  /// No description provided for @noAccountYet.
  ///
  /// In en, this message translates to:
  /// **'No account yet? Create one →'**
  String get noAccountYet;

  /// No description provided for @alreadyRegistered.
  ///
  /// In en, this message translates to:
  /// **'Already registered? Sign in →'**
  String get alreadyRegistered;

  /// No description provided for @modify.
  ///
  /// In en, this message translates to:
  /// **'Edit'**
  String get modify;

  /// No description provided for @oidcDivider.
  ///
  /// In en, this message translates to:
  /// **'SSO OPENID CONNECT (PKCE)'**
  String get oidcDivider;

  /// No description provided for @continueGithub.
  ///
  /// In en, this message translates to:
  /// **'Continue with GitHub'**
  String get continueGithub;

  /// No description provided for @continueGoogle.
  ///
  /// In en, this message translates to:
  /// **'Continue with Google'**
  String get continueGoogle;

  /// No description provided for @pkceNote.
  ///
  /// In en, this message translates to:
  /// **'Authentication via system browser + PKCE S256 (no embedded WebView).'**
  String get pkceNote;

  /// No description provided for @registerSubtitle.
  ///
  /// In en, this message translates to:
  /// **'Create your local AREA account. A single-use confirmation link will be sent to your email address.'**
  String get registerSubtitle;

  /// No description provided for @rateLimitTitle.
  ///
  /// In en, this message translates to:
  /// **'Too many attempts'**
  String get rateLimitTitle;

  /// No description provided for @rateLimitDesc.
  ///
  /// In en, this message translates to:
  /// **'Please wait a moment before trying again.'**
  String get rateLimitDesc;

  /// No description provided for @simulate429.
  ///
  /// In en, this message translates to:
  /// **'Simulate HTTP 429'**
  String get simulate429;

  /// No description provided for @demoQuickAccess.
  ///
  /// In en, this message translates to:
  /// **'Quick demo access (offline)'**
  String get demoQuickAccess;

  /// No description provided for @todayHeader.
  ///
  /// In en, this message translates to:
  /// **'TODAY · DEC 7'**
  String get todayHeader;

  /// No description provided for @executionsWord.
  ///
  /// In en, this message translates to:
  /// **'runs'**
  String get executionsWord;

  /// No description provided for @myWorkflows.
  ///
  /// In en, this message translates to:
  /// **'My workflows'**
  String get myWorkflows;

  /// No description provided for @recentActivity.
  ///
  /// In en, this message translates to:
  /// **'Recent activity'**
  String get recentActivity;

  /// No description provided for @seeAll.
  ///
  /// In en, this message translates to:
  /// **'See all →'**
  String get seeAll;

  /// No description provided for @activeLabel.
  ///
  /// In en, this message translates to:
  /// **'Active'**
  String get activeLabel;

  /// No description provided for @pausedLabel.
  ///
  /// In en, this message translates to:
  /// **'Paused'**
  String get pausedLabel;

  /// No description provided for @succeededLabel.
  ///
  /// In en, this message translates to:
  /// **'Succeeded'**
  String get succeededLabel;

  /// No description provided for @runningLabel.
  ///
  /// In en, this message translates to:
  /// **'Running'**
  String get runningLabel;

  /// No description provided for @failedLabel.
  ///
  /// In en, this message translates to:
  /// **'Failed'**
  String get failedLabel;

  /// No description provided for @noCondition.
  ///
  /// In en, this message translates to:
  /// **'No condition'**
  String get noCondition;

  /// No description provided for @loadingTitle.
  ///
  /// In en, this message translates to:
  /// **'Loading workflows'**
  String get loadingTitle;

  /// No description provided for @loadingSubtitle.
  ///
  /// In en, this message translates to:
  /// **'Retrieving your workflows and latest runs.'**
  String get loadingSubtitle;

  /// No description provided for @emptyTitle.
  ///
  /// In en, this message translates to:
  /// **'No workflows yet'**
  String get emptyTitle;

  /// No description provided for @emptySubtitle.
  ///
  /// In en, this message translates to:
  /// **'Your workflows will appear here. Create and edit them on the web app.'**
  String get emptySubtitle;

  /// No description provided for @offlineTitle.
  ///
  /// In en, this message translates to:
  /// **'Unable to connect'**
  String get offlineTitle;

  /// No description provided for @offlineSubtitle.
  ///
  /// In en, this message translates to:
  /// **'Your connection was interrupted. Saved workflows remain available in read-only mode.'**
  String get offlineSubtitle;

  /// No description provided for @retry.
  ///
  /// In en, this message translates to:
  /// **'Retry'**
  String get retry;

  /// No description provided for @searchWorkflowHint.
  ///
  /// In en, this message translates to:
  /// **'Search a workflow or service…'**
  String get searchWorkflowHint;

  /// No description provided for @webBuilderNotice.
  ///
  /// In en, this message translates to:
  /// **'Node creation & editing happen in the AREA Web builder.'**
  String get webBuilderNotice;

  /// No description provided for @filterAll.
  ///
  /// In en, this message translates to:
  /// **'All'**
  String get filterAll;

  /// No description provided for @filterActive.
  ///
  /// In en, this message translates to:
  /// **'Active'**
  String get filterActive;

  /// No description provided for @filterPaused.
  ///
  /// In en, this message translates to:
  /// **'Paused'**
  String get filterPaused;

  /// No description provided for @groupByService.
  ///
  /// In en, this message translates to:
  /// **'Group by service'**
  String get groupByService;

  /// No description provided for @executionChainTitle.
  ///
  /// In en, this message translates to:
  /// **'Execution pipeline (read-only)'**
  String get executionChainTitle;

  /// No description provided for @lastRun.
  ///
  /// In en, this message translates to:
  /// **'Latest execution'**
  String get lastRun;

  /// No description provided for @fullHistory.
  ///
  /// In en, this message translates to:
  /// **'Full history →'**
  String get fullHistory;

  /// No description provided for @stepTraceTitle.
  ///
  /// In en, this message translates to:
  /// **'Step-by-step trace (step_results)'**
  String get stepTraceTitle;

  /// No description provided for @pendingReviewHeader.
  ///
  /// In en, this message translates to:
  /// **'PENDING REVIEW (APPROVAL ON WEB)'**
  String get pendingReviewHeader;

  /// No description provided for @filterSucceeded.
  ///
  /// In en, this message translates to:
  /// **'Succeeded'**
  String get filterSucceeded;

  /// No description provided for @filterErrors.
  ///
  /// In en, this message translates to:
  /// **'Errors'**
  String get filterErrors;

  /// No description provided for @servicesDiscoveryNote.
  ///
  /// In en, this message translates to:
  /// **'Catalog dynamically discovered from GET /about.json'**
  String get servicesDiscoveryNote;

  /// No description provided for @connected.
  ///
  /// In en, this message translates to:
  /// **'✓ Connected'**
  String get connected;

  /// No description provided for @connectCta.
  ///
  /// In en, this message translates to:
  /// **'Connect →'**
  String get connectCta;

  /// No description provided for @revokeDisconnect.
  ///
  /// In en, this message translates to:
  /// **'Revoke & Disconnect (DELETE /services)'**
  String get revokeDisconnect;

  /// No description provided for @discoveredCapabilities.
  ///
  /// In en, this message translates to:
  /// **'Discovered capabilities (/about.json)'**
  String get discoveredCapabilities;

  /// No description provided for @notificationsTitle.
  ///
  /// In en, this message translates to:
  /// **'Notifications'**
  String get notificationsTitle;

  /// No description provided for @markAllRead.
  ///
  /// In en, this message translates to:
  /// **'Mark all read'**
  String get markAllRead;

  /// No description provided for @unreadFilter.
  ///
  /// In en, this message translates to:
  /// **'Unread'**
  String get unreadFilter;

  /// No description provided for @alertsFilter.
  ///
  /// In en, this message translates to:
  /// **'Alerts'**
  String get alertsFilter;

  /// No description provided for @themeTitle.
  ///
  /// In en, this message translates to:
  /// **'Display theme'**
  String get themeTitle;

  /// No description provided for @planetThemeTitle.
  ///
  /// In en, this message translates to:
  /// **'Planet theme (Accent color)'**
  String get planetThemeTitle;

  /// No description provided for @themeSystem.
  ///
  /// In en, this message translates to:
  /// **'System'**
  String get themeSystem;

  /// No description provided for @themeLight.
  ///
  /// In en, this message translates to:
  /// **'Light'**
  String get themeLight;

  /// No description provided for @themeDark.
  ///
  /// In en, this message translates to:
  /// **'Dark'**
  String get themeDark;

  /// No description provided for @langTitle.
  ///
  /// In en, this message translates to:
  /// **'App language (FIN-04)'**
  String get langTitle;

  /// No description provided for @reduceMotionTitle.
  ///
  /// In en, this message translates to:
  /// **'Reduce orbital animations'**
  String get reduceMotionTitle;

  /// No description provided for @reduceMotionSubtitle.
  ///
  /// In en, this message translates to:
  /// **'Instant transitions · WCAG 2.1 AA'**
  String get reduceMotionSubtitle;

  /// No description provided for @logoutButton.
  ///
  /// In en, this message translates to:
  /// **'Sign out of this session'**
  String get logoutButton;
}

class _AppLocalizationsDelegate
    extends LocalizationsDelegate<AppLocalizations> {
  const _AppLocalizationsDelegate();

  @override
  Future<AppLocalizations> load(Locale locale) {
    return SynchronousFuture<AppLocalizations>(lookupAppLocalizations(locale));
  }

  @override
  bool isSupported(Locale locale) =>
      <String>['en', 'fr'].contains(locale.languageCode);

  @override
  bool shouldReload(_AppLocalizationsDelegate old) => false;
}

AppLocalizations lookupAppLocalizations(Locale locale) {
  // Lookup logic when only language code is specified.
  switch (locale.languageCode) {
    case 'en':
      return AppLocalizationsEn();
    case 'fr':
      return AppLocalizationsFr();
  }

  throw FlutterError(
      'AppLocalizations.delegate failed to load unsupported locale "$locale". This is likely '
      'an issue with the localizations generation tool. Please file an issue '
      'on GitHub with a reproducible sample app and the gen-l10n configuration '
      'that was used.');
}
