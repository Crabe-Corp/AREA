import 'package:flutter/material.dart';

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
    AreaApiClient? apiClient,
  })  : _serverUrl = initialServerUrl,
        _isAuthenticated = startAuthenticated,
        apiClient = apiClient ?? AreaApiClient(baseUrl: initialServerUrl),
        _workflows = DemoFixtures.initialWorkflows(),
        _logs = DemoFixtures.initialLogs(),
        _services = DemoFixtures.initialServices(),
        _notifications = DemoFixtures.initialNotifications();

  final AreaApiClient apiClient;

  String _serverUrl;
  bool _isAuthenticated;
  ThemeMode _themeMode = ThemeMode.light;
  SolarPalette _palette = SolarPalette.venus;
  String _locale = 'fr';
  HomeViewState _homeState = HomeViewState.ready;
  UserProfile _user = DemoFixtures.defaultUser;
  List<AreaWorkflow> _workflows;
  final List<ExecutionLogEntry> _logs;
  List<ServiceConnection> _services;
  List<AppNotificationItem> _notifications;
  ServerDiagnostic? _lastDiagnostic;

  String get serverUrl => _serverUrl;
  bool get isAuthenticated => _isAuthenticated;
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

  void signInSuccess({String? email, String? name}) {
    _user = UserProfile(
      id: _user.id,
      name: (name != null && name.trim().isNotEmpty) ? name.trim() : _user.name,
      email: (email != null && email.trim().isNotEmpty)
          ? email.trim()
          : _user.email,
      role: _user.role,
      locale: _locale,
      isVerified: true,
    );
    _isAuthenticated = true;
    notifyListeners();
  }

  void signOut() {
    apiClient.accessToken = null;
    _isAuthenticated = false;
    notifyListeners();
  }

  void toggleWorkflow(String workflowId, bool enabled) {
    _workflows = _workflows
        .map((w) => w.id == workflowId ? w.copyWith(enabled: enabled) : w)
        .toList();
    notifyListeners();
    // Fire-and-forget sync with backend OpenAPI endpoint when reachable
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
