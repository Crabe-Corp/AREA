import 'dart:async';

import 'package:flutter/material.dart';

import 'l10n/app_localizations.dart';
import 'l10n/app_strings.dart';
import 'models/api_models.dart';
import 'screens/main_shell.dart';
import 'screens/server_config_screen.dart';
import 'services/area_api_client.dart';
import 'theme/solar_theme.dart';

enum HomeViewState { ready, loading, empty, offline }

class AreaAppState extends ChangeNotifier {
  AreaAppState({
    String initialServerUrl = 'http://10.0.2.2:8080',
    bool startAuthenticated = false,
    bool? demoMode,
    AreaApiClient? apiClient,
  })  : _serverUrl = initialServerUrl,
        _isAuthenticated = startAuthenticated,
        _isDemoMode = demoMode ?? (startAuthenticated && apiClient == null),
        apiClient = apiClient ?? AreaApiClient(baseUrl: initialServerUrl),
        _workflows = (demoMode ?? (startAuthenticated && apiClient == null))
            ? DemoFixtures.initialWorkflows()
            : <AreaWorkflow>[],
        _logs = (demoMode ?? (startAuthenticated && apiClient == null))
            ? DemoFixtures.initialLogs()
            : <ExecutionLogEntry>[],
        _services = (demoMode ?? (startAuthenticated && apiClient == null))
            ? DemoFixtures.initialServices()
            : <ServiceConnection>[],
        _notifications = (demoMode ?? (startAuthenticated && apiClient == null))
            ? DemoFixtures.initialNotifications()
            : <AppNotificationItem>[];

  final AreaApiClient apiClient;

  String _serverUrl;
  bool _isAuthenticated;
  bool _isDemoMode;
  ThemeMode _themeMode = ThemeMode.light;
  SolarPalette _palette = SolarPalette.venus;
  String _locale = 'fr';
  HomeViewState _homeState = HomeViewState.ready;
  UserProfile _user = DemoFixtures.defaultUser;
  List<AreaWorkflow> _workflows;
  List<ExecutionLogEntry> _logs;
  List<ServiceConnection> _services;
  List<AppNotificationItem> _notifications;
  ServerDiagnostic? _lastDiagnostic;
  bool _isSyncing = false;
  bool _servicesNotImplemented = false;
  bool _workflowsNotImplemented = false;

  String get serverUrl => _serverUrl;
  bool get isAuthenticated => _isAuthenticated;
  bool get isDemoMode => _isDemoMode;
  ThemeMode get themeMode => _themeMode;
  SolarPalette get palette => _palette;
  String get locale => _locale;
  AppStrings get strings => AppStrings(_locale);
  HomeViewState get homeState => _homeState;
  UserProfile get user => _user;
  List<AreaWorkflow> get workflows => List.unmodifiable(_workflows);
  List<ExecutionLogEntry> get logs => List.unmodifiable(_logs);
  List<ServiceConnection> get services => List.unmodifiable(_services);
  List<AppNotificationItem> get notifications =>
      List.unmodifiable(_notifications);
  ServerDiagnostic? get lastDiagnostic => _lastDiagnostic;
  bool get isSyncing => _isSyncing;
  bool get servicesNotImplemented => _servicesNotImplemented;
  bool get workflowsNotImplemented => _workflowsNotImplemented;

  int get activeWorkflowCount => _workflows.where((w) => w.enabled).length;
  int get unreadNotificationCount =>
      _notifications.where((n) => n.unread).length;
  int get connectedServicesCount => _services.where((s) => s.connected).length;

  void setServerUrl(String url) {
    _serverUrl = url.trim();
    apiClient.baseUrl = _serverUrl;
    notifyListeners();
  }

  Future<ServerDiagnostic> testServerConnection() async {
    final diag = await apiClient.testServerConnection();
    _lastDiagnostic = diag;
    notifyListeners();
    return diag;
  }

  void setThemeMode(ThemeMode mode) {
    _themeMode = mode;
    notifyListeners();
  }

  void setPalette(SolarPalette palette) {
    _palette = palette;
    notifyListeners();
  }

  void setLocale(String lang) {
    if (lang != 'fr' && lang != 'en') return;
    _locale = lang;
    notifyListeners();
  }

  void setHomeState(HomeViewState state) {
    _homeState = state;
    notifyListeners();
  }

  void enableDemoMode({String? email, String? name}) {
    _isDemoMode = true;
    _servicesNotImplemented = false;
    _workflowsNotImplemented = false;
    _workflows = DemoFixtures.initialWorkflows();
    _logs = DemoFixtures.initialLogs();
    _services = DemoFixtures.initialServices();
    _notifications = DemoFixtures.initialNotifications();
    _user = UserProfile(
      id: DemoFixtures.defaultUser.id,
      name: (name != null && name.trim().isNotEmpty)
          ? name.trim()
          : DemoFixtures.defaultUser.name,
      email: (email != null && email.trim().isNotEmpty)
          ? email.trim()
          : DemoFixtures.defaultUser.email,
      role: DemoFixtures.defaultUser.role,
      locale: _locale,
      isVerified: true,
    );
    _homeState = HomeViewState.ready;
    _isAuthenticated = true;
    notifyListeners();
  }

  void signInSuccess({String? email, String? name}) {
    _isDemoMode = false;
    _servicesNotImplemented = false;
    _workflowsNotImplemented = false;
    _workflows = <AreaWorkflow>[];
    _logs = <ExecutionLogEntry>[];
    _services = <ServiceConnection>[];
    _notifications = <AppNotificationItem>[];
    _user = UserProfile(
      id: '',
      name: (name != null && name.trim().isNotEmpty)
          ? name.trim()
          : (email?.split('@').first ?? 'Utilisateur'),
      email: (email != null && email.trim().isNotEmpty) ? email.trim() : '',
      role: 'user',
      locale: _locale,
      isVerified: true,
    );
    _homeState = HomeViewState.loading;
    _isAuthenticated = true;
    notifyListeners();
    if (apiClient.hasSession) {
      unawaited(syncWithBackend());
    } else {
      _homeState = HomeViewState.empty;
      notifyListeners();
    }
  }

  Future<void> syncWithBackend() async {
    if (_isDemoMode || !apiClient.hasSession || _isSyncing) return;
    _isSyncing = true;
    notifyListeners();

    try {
      try {
        final me = await apiClient.getMe();
        _user = me;
        if (me.locale == 'fr' || me.locale == 'en') {
          _locale = me.locale;
        }
      } catch (_) {}

      Map<String, AboutServiceCatalog> catalog = const {};
      try {
        catalog = await apiClient.fetchAboutCatalog();
      } catch (_) {}

      try {
        final remoteServices = await apiClient.fetchServices(catalog: catalog);
        _servicesNotImplemented = false;
        _services = remoteServices;
      } on ApiClientException catch (e) {
        if (e.statusCode == 501) {
          _servicesNotImplemented = true;
          _services = catalog.values
              .map((cat) => ServiceConnection.fromBackendJson(
                    {'service': cat.name, 'connected': false},
                    capabilities: cat.capabilities,
                  ))
              .toList();
        }
      } catch (_) {}

      try {
        final remoteWorkflows = await apiClient.fetchWorkflows();
        _workflowsNotImplemented = false;
        final logLists = await Future.wait(
          remoteWorkflows.map((wf) async {
            try {
              return await apiClient.fetchWorkflowLogs(
                wf.id,
                workflowName: wf.name,
                triggerSource: wf.triggerService,
              );
            } catch (_) {
              return const <ExecutionLogEntry>[];
            }
          }),
        );

        final allLogs = <ExecutionLogEntry>[];
        final enrichedWorkflows = <AreaWorkflow>[];
        for (var i = 0; i < remoteWorkflows.length; i++) {
          final wf = remoteWorkflows[i];
          final wfLogs = logLists[i];
          allLogs.addAll(wfLogs);
          if (wfLogs.isEmpty) {
            enrichedWorkflows.add(wf);
          } else {
            final okCount =
                wfLogs.where((l) => l.status == RunStatus.ok).length;
            final avgMs = wfLogs.fold<int>(0, (acc, l) => acc + l.durationMs) ~/
                wfLogs.length;
            final latest = wfLogs.first;
            enrichedWorkflows.add(
              wf.copyWith(
                totalRuns: wfLogs.length,
                successRatePercent: ((okCount * 100) / wfLogs.length).round(),
                avgDurationMs: avgMs,
                lastStatus: latest.status,
                lastRunLabel: '${latest.timeLabel} (${latest.durationMs} ms)',
              ),
            );
          }
        }
        allLogs.sort((a, b) => b.timestampFull.compareTo(a.timestampFull));
        _workflows = enrichedWorkflows;
        _logs = allLogs;
        _homeState =
            _workflows.isEmpty ? HomeViewState.empty : HomeViewState.ready;
      } on ApiClientException catch (e) {
        if (e.statusCode == 501) {
          _workflowsNotImplemented = true;
          _workflows = <AreaWorkflow>[];
          _logs = <ExecutionLogEntry>[];
          _homeState = HomeViewState.empty;
        }
      } catch (_) {}
    } finally {
      _isSyncing = false;
      notifyListeners();
    }
  }

  Future<WorkflowRunResult?> runWorkflow(
    String workflowId, {
    bool dryRun = false,
  }) async {
    if (!apiClient.hasSession) return null;
    final res = dryRun
        ? await apiClient.dryRunWorkflow(workflowId)
        : await apiClient.executeWorkflow(workflowId);
    if (!dryRun) {
      unawaited(syncWithBackend());
    }
    return res;
  }

  Future<PreflightDiagnostic?> checkWorkflowPreflight(String workflowId) async {
    if (!apiClient.hasSession) return null;
    return apiClient.preflightWorkflow(workflowId);
  }

  Future<OAuthAuthorizeInfo?> requestServiceAuthorization(
    String serviceId,
  ) async {
    if (!apiClient.hasSession) return null;
    return apiClient.getServiceAuthorizeUrl(serviceId);
  }

  Future<void> completeServiceOAuthCallback({
    required String serviceId,
    required String code,
    required String state,
  }) async {
    if (!apiClient.hasSession) return;
    await apiClient.completeServiceOAuthCallback(
      serviceId: serviceId,
      code: code,
      state: state,
    );
    await syncWithBackend();
  }

  Future<String?> requestServiceAuthorizationUrl(String serviceId) async {
    if (!apiClient.hasSession) return null;
    final info = await apiClient.getServiceAuthorizeUrl(serviceId);
    return info.authorizationUrl;
  }

  Future<Map<String, dynamic>?> fetchServiceOAuthConfig(
    String serviceId,
  ) async {
    if (!apiClient.hasSession) return null;
    return apiClient.getServiceOAuthConfig(serviceId);
  }

  Future<void> saveServiceOAuthConfig(
    String serviceId,
    Map<String, dynamic> payload,
  ) async {
    if (!apiClient.hasSession) return;
    await apiClient.saveServiceOAuthConfig(serviceId, payload);
    await syncWithBackend();
  }

  Future<void> saveServiceCredentials(
    String serviceId,
    Map<String, String> credentials,
  ) async {
    if (!apiClient.hasSession) return;
    await apiClient.saveServiceCredentials(serviceId, credentials);
    await syncWithBackend();
  }

  Future<HookPollResult?> pollWorkflowHook(String workflowId) async {
    if (!apiClient.hasSession) return null;
    final res = await apiClient.pollHookNow(workflowId);
    if (res.eventsDispatched > 0) {
      unawaited(syncWithBackend());
    }
    return res;
  }

  Future<Map<String, dynamic>> exportGdprData() async {
    if (!apiClient.hasSession) {
      throw const ApiClientException(
        statusCode: 401,
        message: 'Authentication required',
      );
    }
    return apiClient.exportGdprData();
  }

  Future<void> deleteMyAccount() async {
    if (apiClient.hasSession) {
      await apiClient.deleteMyAccount();
    }
    _isDemoMode = false;
    _servicesNotImplemented = false;
    _workflowsNotImplemented = false;
    _user = DemoFixtures.defaultUser;
    _workflows = <AreaWorkflow>[];
    _logs = <ExecutionLogEntry>[];
    _services = <ServiceConnection>[];
    _notifications = <AppNotificationItem>[];
    _homeState = HomeViewState.ready;
    _isAuthenticated = false;
    notifyListeners();
  }

  void signOut() {
    unawaited(apiClient.logout());
    _isDemoMode = false;
    _servicesNotImplemented = false;
    _workflowsNotImplemented = false;
    _user = DemoFixtures.defaultUser;
    _workflows = <AreaWorkflow>[];
    _logs = <ExecutionLogEntry>[];
    _services = <ServiceConnection>[];
    _notifications = <AppNotificationItem>[];
    _homeState = HomeViewState.ready;
    _isAuthenticated = false;
    notifyListeners();
  }

  void toggleWorkflow(String workflowId, bool enabled) {
    _workflows = _workflows
        .map((w) => w.id == workflowId ? w.copyWith(enabled: enabled) : w)
        .toList();
    notifyListeners();
    apiClient.toggleWorkflow(workflowId).catchError((_) => false);
  }

  void toggleServiceConnection(String serviceId, bool connected) {
    _services = _services
        .map((s) => s.id == serviceId ? s.copyWith(connected: connected) : s)
        .toList();
    notifyListeners();
    if (!connected) {
      apiClient.disconnectService(serviceId).catchError((_) => false);
    }
  }

  void markAllNotificationsRead() {
    _notifications =
        _notifications.map((n) => n.copyWith(unread: false)).toList();
    notifyListeners();
  }

  void markNotificationRead(String id) {
    _notifications = _notifications
        .map((n) => n.id == id ? n.copyWith(unread: false) : n)
        .toList();
    notifyListeners();
  }

  ExecutionLogEntry? findLogById(int id) {
    for (final l in _logs) {
      if (l.id == id) return l;
    }
    return null;
  }

  List<ExecutionLogEntry> logsForWorkflow(String workflowId) {
    return _logs.where((l) => l.workflowId == workflowId).toList();
  }
}

class AreaAppScope extends InheritedNotifier<AreaAppState> {
  const AreaAppScope({
    super.key,
    required AreaAppState state,
    required super.child,
  }) : super(notifier: state);

  static AreaAppState of(BuildContext context) {
    final scope = context.dependOnInheritedWidgetOfExactType<AreaAppScope>();
    assert(scope != null, 'AreaAppScope not found in widget tree');
    return scope!.notifier!;
  }
}

class AreaApp extends StatefulWidget {
  const AreaApp({super.key, this.initialState});

  final AreaAppState? initialState;

  @override
  State<AreaApp> createState() => _AreaAppState();
}

class _AreaAppState extends State<AreaApp> {
  late final AreaAppState _state;

  @override
  void initState() {
    super.initState();
    _state = widget.initialState ?? AreaAppState();
  }

  @override
  void dispose() {
    if (widget.initialState == null) {
      _state.dispose();
    }
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    return AreaAppScope(
      state: _state,
      child: AnimatedBuilder(
        animation: _state,
        builder: (context, _) {
          return MaterialApp(
            title: 'SOLAR · AREA',
            debugShowCheckedModeBanner: false,
            locale: Locale(_state.locale),
            localizationsDelegates: AppLocalizations.localizationsDelegates,
            supportedLocales: AppLocalizations.supportedLocales,
            theme: SolarTheme.light(_state.palette),
            darkTheme: SolarTheme.dark(_state.palette),
            themeMode: _state.themeMode,
            home: _state.isAuthenticated
                ? const MainShell()
                : const ServerConfigScreen(),
          );
        },
      ),
    );
  }
}
