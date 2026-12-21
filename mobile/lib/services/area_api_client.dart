import 'dart:async';
import 'dart:convert';
import 'dart:math';

import 'package:crypto/crypto.dart';
import 'package:http/http.dart' as http;

import '../models/api_models.dart';

class PkcePair {
  const PkcePair({required this.codeVerifier, required this.codeChallenge});

  final String codeVerifier;
  final String codeChallenge;

  static PkcePair generate() {
    const chars =
        'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-._~';
    final rng = Random.secure();
    final verifier =
        List.generate(64, (_) => chars[rng.nextInt(chars.length)]).join();
    final digest = sha256.convert(utf8.encode(verifier)).bytes;
    final challenge = base64UrlEncode(digest).replaceAll('=', '');
    return PkcePair(codeVerifier: verifier, codeChallenge: challenge);
  }
}

class RateLimitException implements Exception {
  const RateLimitException(
      {required this.retryAfterSeconds, required this.message});

  final int retryAfterSeconds;
  final String message;

  @override
  String toString() => 'RateLimitException($retryAfterSeconds s): $message';
}

class ApiClientException implements Exception {
  const ApiClientException({required this.statusCode, required this.message});

  final int statusCode;
  final String message;

  @override
  String toString() => 'ApiClientException($statusCode): $message';
}

class AreaApiClient {
  AreaApiClient({
    required this.baseUrl,
    http.Client? httpClient,
    this.accessToken,
    this.refreshToken,
  }) : _http = httpClient ?? http.Client();

  String baseUrl;
  String? accessToken;
  String? refreshToken;
  final http.Client _http;

  bool get hasSession => accessToken != null && accessToken!.isNotEmpty;

  String get _cleanBase => baseUrl.endsWith('/')
      ? baseUrl.substring(0, baseUrl.length - 1)
      : baseUrl;

  Map<String, String> _headers({bool auth = true}) {
    final map = <String, String>{
      'Accept': 'application/json',
      'Content-Type': 'application/json',
    };
    if (auth && accessToken != null && accessToken!.isNotEmpty) {
      map['Authorization'] = 'Bearer $accessToken';
    }
    return map;
  }

  Future<ServerDiagnostic> testServerConnection() async {
    final sw = Stopwatch()..start();
    try {
      final healthRes = await _http
          .get(Uri.parse('$_cleanBase/health'), headers: _headers(auth: false))
          .timeout(const Duration(seconds: 4));
      final aboutRes = await _http
          .get(Uri.parse('$_cleanBase/about.json'),
              headers: _headers(auth: false))
          .timeout(const Duration(seconds: 4));
      sw.stop();

      if (healthRes.statusCode >= 200 &&
          healthRes.statusCode < 300 &&
          aboutRes.statusCode >= 200 &&
          aboutRes.statusCode < 300) {
        final healthJson = jsonDecode(healthRes.body) as Map<String, dynamic>;
        final aboutJson = jsonDecode(aboutRes.body) as Map<String, dynamic>;
        final serverMap = aboutJson['server'] as Map<String, dynamic>?;
        final services = (serverMap?['services'] as List?) ?? const [];
        return ServerDiagnostic(
          reachable: true,
          version: healthJson['version']?.toString() ?? '0.2.0',
          latencyMs: sw.elapsedMilliseconds,
          servicesCount: services.length,
          message: 'GET /about.json · 200 OK · ${sw.elapsedMilliseconds} ms',
        );
      }
      return ServerDiagnostic(
        reachable: false,
        version: '—',
        latencyMs: sw.elapsedMilliseconds,
        servicesCount: 0,
        message: 'HTTP ${healthRes.statusCode} / ${aboutRes.statusCode}',
      );
    } on TimeoutException {
      return const ServerDiagnostic(
        reachable: false,
        version: '—',
        latencyMs: 0,
        servicesCount: 0,
        message: 'Timeout (> 4s)',
      );
    } catch (e) {
      return ServerDiagnostic(
        reachable: false,
        version: '—',
        latencyMs: 0,
        servicesCount: 0,
        message: e.toString(),
      );
    }
  }

  Future<TokenPair> login({
    required String email,
    required String password,
  }) async {
    final res = await _http
        .post(
          Uri.parse('$_cleanBase/api/v1/auth/login'),
          headers: _headers(auth: false),
          body: jsonEncode({'email': email, 'password': password}),
        )
        .timeout(const Duration(seconds: 6));

    if (res.statusCode == 429) {
      final retryHeader = int.tryParse(res.headers['retry-after'] ?? '') ?? 45;
      throw RateLimitException(
        retryAfterSeconds: retryHeader,
        message: 'Too many login attempts',
      );
    }
    if (res.statusCode >= 200 && res.statusCode < 300) {
      final pair =
          TokenPair.fromJson(jsonDecode(res.body) as Map<String, dynamic>);
      accessToken = pair.accessToken;
      refreshToken = pair.refreshToken;
      return pair;
    }
    throw ApiClientException(
      statusCode: res.statusCode,
      message: 'Login failed (${res.statusCode})',
    );
  }

  Future<void> register({
    required String name,
    required String email,
    required String password,
    required String locale,
  }) async {
    final res = await _http
        .post(
          Uri.parse('$_cleanBase/api/v1/auth/register'),
          headers: _headers(auth: false),
          body: jsonEncode({
            'name': name,
            'email': email,
            'password': password,
            'locale': locale,
          }),
        )
        .timeout(const Duration(seconds: 6));

    if (res.statusCode == 429) {
      final retryHeader = int.tryParse(res.headers['retry-after'] ?? '') ?? 60;
      throw RateLimitException(
        retryAfterSeconds: retryHeader,
        message: 'Too many registration attempts',
      );
    }
    if (res.statusCode < 200 || res.statusCode >= 300) {
      throw ApiClientException(
        statusCode: res.statusCode,
        message: 'Registration failed (${res.statusCode})',
      );
    }
  }

  Future<http.Response> _withAuthRetry(
    Future<http.Response> Function() requestFn,
  ) async {
    var res = await requestFn();
    if (res.statusCode == 401 &&
        refreshToken != null &&
        refreshToken!.isNotEmpty) {
      final refreshed = await refreshTokens();
      if (refreshed != null) {
        res = await requestFn();
      }
    }
    return res;
  }

  Future<TokenPair?> refreshTokens() async {
    final rt = refreshToken;
    if (rt == null || rt.isEmpty) return null;
    final res = await _http
        .post(
          Uri.parse('$_cleanBase/api/v1/auth/refresh'),
          headers: _headers(auth: false),
          body: jsonEncode({'refresh_token': rt}),
        )
        .timeout(const Duration(seconds: 6));
    if (res.statusCode >= 200 && res.statusCode < 300) {
      final pair =
          TokenPair.fromJson(jsonDecode(res.body) as Map<String, dynamic>);
      accessToken = pair.accessToken;
      refreshToken = pair.refreshToken;
      return pair;
    }
    return null;
  }

  Future<bool> verifyEmail(String token) async {
    final res = await _http
        .post(
          Uri.parse('$_cleanBase/api/v1/auth/verify'),
          headers: _headers(auth: false),
          body: jsonEncode({'token': token}),
        )
        .timeout(const Duration(seconds: 6));
    return res.statusCode >= 200 && res.statusCode < 300;
  }

  Future<bool> resendVerification(String email) async {
    final res = await _http
        .post(
          Uri.parse('$_cleanBase/api/v1/auth/resend-verification'),
          headers: _headers(auth: false),
          body: jsonEncode({'email': email}),
        )
        .timeout(const Duration(seconds: 6));
    return res.statusCode >= 200 && res.statusCode < 300;
  }

  Future<UserProfile> getMe() async {
    final res = await _withAuthRetry(() => _http
        .get(Uri.parse('$_cleanBase/api/v1/auth/me'), headers: _headers())
        .timeout(const Duration(seconds: 6)));
    if (res.statusCode >= 200 && res.statusCode < 300) {
      return UserProfile.fromJson(jsonDecode(res.body) as Map<String, dynamic>);
    }
    throw ApiClientException(
      statusCode: res.statusCode,
      message: 'Failed to load profile (${res.statusCode})',
    );
  }

  Future<void> logout() async {
    final rt = refreshToken;
    if (rt != null && rt.isNotEmpty) {
      try {
        await _http
            .post(
              Uri.parse('$_cleanBase/api/v1/auth/logout'),
              headers: _headers(),
              body: jsonEncode({'refresh_token': rt}),
            )
            .timeout(const Duration(seconds: 4));
      } catch (_) {}
    }
    accessToken = null;
    refreshToken = null;
  }

  Future<OAuthAuthorizeInfo> getOidcAuthorizeUrl(
    String provider, {
    String? codeChallenge,
    String codeChallengeMethod = 'S256',
    String? redirectUri,
  }) async {
    final qp = <String, String>{};
    if (codeChallenge != null && codeChallenge.isNotEmpty) {
      qp['code_challenge'] = codeChallenge;
      qp['code_challenge_method'] = codeChallengeMethod;
    }
    if (redirectUri != null && redirectUri.isNotEmpty) {
      qp['redirect_uri'] = redirectUri;
    }
    final uri = Uri.parse('$_cleanBase/api/v1/auth/oidc/$provider/authorize')
        .replace(queryParameters: qp.isEmpty ? null : qp);
    final res = await _http
        .get(uri, headers: _headers(auth: false))
        .timeout(const Duration(seconds: 6));
    if (res.statusCode >= 200 && res.statusCode < 300) {
      return OAuthAuthorizeInfo.fromJson(
        jsonDecode(res.body) as Map<String, dynamic>,
      );
    }
    throw ApiClientException(
      statusCode: res.statusCode,
      message: 'OIDC authorize failed (${res.statusCode})',
    );
  }

  Future<TokenPair> oidcLogin(
    String provider, {
    required String code,
    required String state,
    String? codeVerifier,
    String? redirectUri,
  }) async {
    final qp = <String, String>{
      'code': code,
      'state': state,
      if (codeVerifier != null && codeVerifier.isNotEmpty)
        'code_verifier': codeVerifier,
      if (redirectUri != null && redirectUri.isNotEmpty)
        'redirect_uri': redirectUri,
    };
    final uri = Uri.parse('$_cleanBase/api/v1/auth/oidc/$provider')
        .replace(queryParameters: qp);
    final res = await _http
        .get(uri, headers: _headers(auth: false))
        .timeout(const Duration(seconds: 8));
    if (res.statusCode >= 200 && res.statusCode < 300) {
      final pair =
          TokenPair.fromJson(jsonDecode(res.body) as Map<String, dynamic>);
      accessToken = pair.accessToken;
      refreshToken = pair.refreshToken;
      return pair;
    }
    throw ApiClientException(
      statusCode: res.statusCode,
      message: 'OIDC login failed (${res.statusCode})',
    );
  }

  Future<Map<String, AboutServiceCatalog>> fetchAboutCatalog() async {
    final res = await _http
        .get(Uri.parse('$_cleanBase/about.json'),
            headers: _headers(auth: false))
        .timeout(const Duration(seconds: 5));
    if (res.statusCode < 200 || res.statusCode >= 300) {
      throw ApiClientException(
        statusCode: res.statusCode,
        message: 'Failed to load /about.json (${res.statusCode})',
      );
    }
    final decoded = jsonDecode(res.body) as Map<String, dynamic>;
    final server = (decoded['server'] as Map<String, dynamic>?) ?? const {};
    final list = (server['services'] as List? ?? const [])
        .whereType<Map<String, dynamic>>();
    final result = <String, AboutServiceCatalog>{};
    for (final item in list) {
      final cat = AboutServiceCatalog.fromJson(item);
      if (cat.name.isNotEmpty) {
        result[cat.name.toLowerCase()] = cat;
      }
    }
    return result;
  }

  Future<List<ServiceConnection>> fetchServices({
    Map<String, AboutServiceCatalog>? catalog,
  }) async {
    final res = await _withAuthRetry(() => _http
        .get(Uri.parse('$_cleanBase/api/v1/services'), headers: _headers())
        .timeout(const Duration(seconds: 6)));
    if (res.statusCode < 200 || res.statusCode >= 300) {
      throw ApiClientException(
        statusCode: res.statusCode,
        message: 'Failed to load services (${res.statusCode})',
      );
    }
    final rawList =
        (jsonDecode(res.body) as List).whereType<Map<String, dynamic>>();
    return rawList.map((item) {
      final key = item['service']?.toString().toLowerCase() ?? '';
      return ServiceConnection.fromBackendJson(
        item,
        capabilities: catalog?[key]?.capabilities ?? const [],
      );
    }).toList();
  }

  Future<OAuthAuthorizeInfo> getServiceAuthorizeUrl(String serviceId) async {
    final res = await _withAuthRetry(() => _http
        .get(
          Uri.parse('$_cleanBase/api/v1/services/$serviceId/authorize'),
          headers: _headers(),
        )
        .timeout(const Duration(seconds: 6)));
    if (res.statusCode >= 200 && res.statusCode < 300) {
      return OAuthAuthorizeInfo.fromJson(
        jsonDecode(res.body) as Map<String, dynamic>,
      );
    }
    throw ApiClientException(
      statusCode: res.statusCode,
      message: _extractError(
        res.body,
        'Failed to authorize $serviceId (${res.statusCode})',
      ),
    );
  }

  Future<Map<String, dynamic>> getServiceOAuthConfig(String serviceId) async {
    final res = await _withAuthRetry(() => _http
        .get(
          Uri.parse('$_cleanBase/api/v1/services/$serviceId/oauth-config'),
          headers: _headers(),
        )
        .timeout(const Duration(seconds: 6)));
    if (res.statusCode >= 200 && res.statusCode < 300) {
      return jsonDecode(res.body) as Map<String, dynamic>;
    }
    throw ApiClientException(
      statusCode: res.statusCode,
      message: _extractError(
        res.body,
        'Failed to load OAuth2 config (${res.statusCode})',
      ),
    );
  }

  Future<Map<String, dynamic>> saveServiceOAuthConfig(
    String serviceId,
    Map<String, dynamic> payload,
  ) async {
    final res = await _withAuthRetry(() => _http
        .put(
          Uri.parse('$_cleanBase/api/v1/services/$serviceId/oauth-config'),
          headers: _headers(),
          body: jsonEncode(payload),
        )
        .timeout(const Duration(seconds: 6)));
    if (res.statusCode >= 200 && res.statusCode < 300) {
      return jsonDecode(res.body) as Map<String, dynamic>;
    }
    throw ApiClientException(
      statusCode: res.statusCode,
      message: _extractError(
        res.body,
        'Failed to save OAuth2 config (${res.statusCode})',
      ),
    );
  }

  Future<void> completeServiceOAuthCallback({
    required String serviceId,
    required String code,
    required String state,
  }) async {
    final uri = Uri.parse('$_cleanBase/api/v1/services/$serviceId/callback')
        .replace(queryParameters: {'code': code, 'state': state});
    final res = await _withAuthRetry(
      () => _http
          .get(uri, headers: _headers())
          .timeout(const Duration(seconds: 10)),
    );
    if (res.statusCode >= 200 && res.statusCode < 300) {
      return;
    }
    throw ApiClientException(
      statusCode: res.statusCode,
      message: _extractError(
        res.body,
        'OAuth2 callback failed (${res.statusCode})',
      ),
    );
  }

  Future<void> saveServiceCredentials(
    String serviceId,
    Map<String, String> credentials,
  ) async {
    final res = await _withAuthRetry(() => _http
        .post(
          Uri.parse('$_cleanBase/api/v1/services/$serviceId/credentials'),
          headers: _headers(),
          body: jsonEncode({'credentials': credentials}),
        )
        .timeout(const Duration(seconds: 6)));
    if (res.statusCode >= 200 && res.statusCode < 300) {
      return;
    }
    throw ApiClientException(
      statusCode: res.statusCode,
      message: _extractError(
        res.body,
        'Failed to save credentials (${res.statusCode})',
      ),
    );
  }

  Future<List<AreaWorkflow>> fetchWorkflows() async {
    final res = await _withAuthRetry(() => _http
        .get(Uri.parse('$_cleanBase/api/v1/workflows'), headers: _headers())
        .timeout(const Duration(seconds: 6)));
    if (res.statusCode < 200 || res.statusCode >= 300) {
      throw ApiClientException(
        statusCode: res.statusCode,
        message: 'Failed to load workflows (${res.statusCode})',
      );
    }
    final list =
        (jsonDecode(res.body) as List).whereType<Map<String, dynamic>>();
    return list.map(AreaWorkflow.fromBackendJson).toList();
  }

  Future<AreaWorkflow> getWorkflow(String workflowId) async {
    final res = await _withAuthRetry(() => _http
        .get(
          Uri.parse('$_cleanBase/api/v1/workflows/$workflowId'),
          headers: _headers(),
        )
        .timeout(const Duration(seconds: 6)));
    if (res.statusCode >= 200 && res.statusCode < 300) {
      return AreaWorkflow.fromBackendJson(
        jsonDecode(res.body) as Map<String, dynamic>,
      );
    }
    throw ApiClientException(
      statusCode: res.statusCode,
      message: 'Failed to load workflow (${res.statusCode})',
    );
  }

  Future<AreaWorkflow> createWorkflow(Map<String, dynamic> payload) async {
    final res = await _withAuthRetry(() => _http
        .post(
          Uri.parse('$_cleanBase/api/v1/workflows'),
          headers: _headers(),
          body: jsonEncode(payload),
        )
        .timeout(const Duration(seconds: 6)));
    if (res.statusCode >= 200 && res.statusCode < 300) {
      return AreaWorkflow.fromBackendJson(
        jsonDecode(res.body) as Map<String, dynamic>,
      );
    }
    throw ApiClientException(
      statusCode: res.statusCode,
      message: 'Failed to create workflow (${res.statusCode})',
    );
  }

  Future<AreaWorkflow> updateWorkflow(
    String workflowId,
    Map<String, dynamic> payload,
  ) async {
    final res = await _withAuthRetry(() => _http
        .patch(
          Uri.parse('$_cleanBase/api/v1/workflows/$workflowId'),
          headers: _headers(),
          body: jsonEncode(payload),
        )
        .timeout(const Duration(seconds: 6)));
    if (res.statusCode >= 200 && res.statusCode < 300) {
      return AreaWorkflow.fromBackendJson(
        jsonDecode(res.body) as Map<String, dynamic>,
      );
    }
    throw ApiClientException(
      statusCode: res.statusCode,
      message: 'Failed to update workflow (${res.statusCode})',
    );
  }

  Future<bool> deleteWorkflow(String workflowId) async {
    final res = await _withAuthRetry(() => _http
        .delete(
          Uri.parse('$_cleanBase/api/v1/workflows/$workflowId'),
          headers: _headers(),
        )
        .timeout(const Duration(seconds: 6)));
    return res.statusCode >= 200 && res.statusCode < 300;
  }

  Future<bool> toggleWorkflow(String workflowId) async {
    final res = await _withAuthRetry(() => _http
        .post(
          Uri.parse('$_cleanBase/api/v1/workflows/$workflowId/toggle'),
          headers: _headers(),
        )
        .timeout(const Duration(seconds: 5)));
    return res.statusCode >= 200 && res.statusCode < 300;
  }

  Future<PreflightDiagnostic> preflightWorkflow(String workflowId) async {
    final res = await _withAuthRetry(() => _http
        .post(
          Uri.parse('$_cleanBase/api/v1/workflows/$workflowId/preflight'),
          headers: _headers(),
        )
        .timeout(const Duration(seconds: 8)));
    if (res.statusCode >= 200 && res.statusCode < 300) {
      return PreflightDiagnostic.fromJson(
        jsonDecode(res.body) as Map<String, dynamic>,
      );
    }
    throw ApiClientException(
      statusCode: res.statusCode,
      message: 'Preflight failed (${res.statusCode})',
    );
  }

  Future<WorkflowRunResult> dryRunWorkflow(
    String workflowId, {
    Map<String, dynamic>? triggerPayload,
  }) async {
    final res = await _withAuthRetry(() => _http
        .post(
          Uri.parse('$_cleanBase/api/v1/workflows/$workflowId/dry-run'),
          headers: _headers(),
          body: jsonEncode({
            if (triggerPayload != null) 'trigger_payload': triggerPayload,
          }),
        )
        .timeout(const Duration(seconds: 10)));
    if (res.statusCode >= 200 && res.statusCode < 300) {
      return WorkflowRunResult.fromJson(
        jsonDecode(res.body) as Map<String, dynamic>,
      );
    }
    throw ApiClientException(
      statusCode: res.statusCode,
      message: 'Dry-run failed (${res.statusCode})',
    );
  }

  Future<WorkflowRunResult> executeWorkflow(
    String workflowId, {
    Map<String, dynamic>? triggerPayload,
  }) async {
    final res = await _withAuthRetry(() => _http
        .post(
          Uri.parse('$_cleanBase/api/v1/workflows/$workflowId/execute'),
          headers: _headers(),
          body: jsonEncode({
            'trigger_payload': triggerPayload ?? const <String, dynamic>{},
          }),
        )
        .timeout(const Duration(seconds: 15)));
    if (res.statusCode >= 200 && res.statusCode < 300) {
      return WorkflowRunResult.fromJson(
        jsonDecode(res.body) as Map<String, dynamic>,
      );
    }
    throw ApiClientException(
      statusCode: res.statusCode,
      message: 'Execute failed (${res.statusCode})',
    );
  }

  Future<List<ExecutionLogEntry>> fetchWorkflowLogs(
    String workflowId, {
    required String workflowName,
    required String triggerSource,
  }) async {
    final res = await _withAuthRetry(() => _http
        .get(
          Uri.parse('$_cleanBase/api/v1/workflows/$workflowId/logs'),
          headers: _headers(),
        )
        .timeout(const Duration(seconds: 6)));
    if (res.statusCode < 200 || res.statusCode >= 300) {
      throw ApiClientException(
        statusCode: res.statusCode,
        message: 'Failed to load logs (${res.statusCode})',
      );
    }
    final list =
        (jsonDecode(res.body) as List).whereType<Map<String, dynamic>>();
    return list
        .map((item) => ExecutionLogEntry.fromBackendJson(
              item,
              workflowName: workflowName,
              triggerSource: triggerSource,
            ))
        .toList();
  }

  Future<HookInfo> getWorkflowHook(String workflowId) async {
    final res = await _withAuthRetry(() => _http
        .get(
          Uri.parse('$_cleanBase/api/v1/workflows/$workflowId/hook'),
          headers: _headers(),
        )
        .timeout(const Duration(seconds: 6)));
    if (res.statusCode >= 200 && res.statusCode < 300) {
      return HookInfo.fromJson(jsonDecode(res.body) as Map<String, dynamic>);
    }
    throw ApiClientException(
      statusCode: res.statusCode,
      message: 'Failed to load hook (${res.statusCode})',
    );
  }

  Future<HookInfo> updateWorkflowHook(
    String workflowId, {
    String? triggerType,
    int? pollIntervalSec,
    bool? enabled,
  }) async {
    final res = await _withAuthRetry(() => _http
        .patch(
          Uri.parse('$_cleanBase/api/v1/workflows/$workflowId/hook'),
          headers: _headers(),
          body: jsonEncode({
            if (triggerType != null) 'trigger_type': triggerType,
            if (pollIntervalSec != null) 'poll_interval_sec': pollIntervalSec,
            if (enabled != null) 'enabled': enabled,
          }),
        )
        .timeout(const Duration(seconds: 6)));
    if (res.statusCode >= 200 && res.statusCode < 300) {
      return HookInfo.fromJson(jsonDecode(res.body) as Map<String, dynamic>);
    }
    throw ApiClientException(
      statusCode: res.statusCode,
      message: 'Failed to update hook (${res.statusCode})',
    );
  }

  Future<HookPollResult> pollHookNow(String workflowId) async {
    final res = await _withAuthRetry(() => _http
        .post(
          Uri.parse('$_cleanBase/api/v1/workflows/$workflowId/hook/poll-now'),
          headers: _headers(),
        )
        .timeout(const Duration(seconds: 10)));
    if (res.statusCode >= 200 && res.statusCode < 300) {
      return HookPollResult.fromJson(
        jsonDecode(res.body) as Map<String, dynamic>,
      );
    }
    throw ApiClientException(
      statusCode: res.statusCode,
      message: 'Hook poll failed (${res.statusCode})',
    );
  }

  Future<Map<String, dynamic>> exportGdprData() async {
    final res = await _withAuthRetry(() => _http
        .get(
          Uri.parse('$_cleanBase/api/v1/auth/me/export'),
          headers: _headers(),
        )
        .timeout(const Duration(seconds: 10)));
    if (res.statusCode >= 200 && res.statusCode < 300) {
      return jsonDecode(res.body) as Map<String, dynamic>;
    }
    throw ApiClientException(
      statusCode: res.statusCode,
      message: _extractError(
        res.body,
        'Failed to export GDPR data (${res.statusCode})',
      ),
    );
  }

  Future<void> deleteMyAccount() async {
    final res = await _withAuthRetry(() => _http
        .delete(
          Uri.parse('$_cleanBase/api/v1/auth/me'),
          headers: _headers(),
        )
        .timeout(const Duration(seconds: 10)));
    if (res.statusCode >= 200 && res.statusCode < 300) {
      accessToken = null;
      refreshToken = null;
      return;
    }
    throw ApiClientException(
      statusCode: res.statusCode,
      message: _extractError(
        res.body,
        'Failed to delete account (${res.statusCode})',
      ),
    );
  }

  Future<bool> disconnectService(String serviceId) async {
    final res = await _withAuthRetry(() => _http
        .delete(
          Uri.parse('$_cleanBase/api/v1/services/$serviceId'),
          headers: _headers(),
        )
        .timeout(const Duration(seconds: 5)));
    return res.statusCode >= 200 && res.statusCode < 300;
  }

  String _extractError(String body, String fallback) {
    try {
      final decoded = jsonDecode(body);
      if (decoded is Map<String, dynamic>) {
        final detail = decoded['detail']?.toString();
        if (detail != null && detail.isNotEmpty) return detail;
      }
    } catch (_) {}
    return fallback;
  }
}
