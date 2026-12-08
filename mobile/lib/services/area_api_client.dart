import 'dart:async';
import 'dart:convert';

import 'package:http/http.dart' as http;

import '../models/api_models.dart';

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

/// HTTP client implementing the AREA OpenAPI v3 contract.
class AreaApiClient {
  AreaApiClient({
    required this.baseUrl,
    http.Client? httpClient,
    this.accessToken,
  }) : _http = httpClient ?? http.Client();

  String baseUrl;
  String? accessToken;
  final http.Client _http;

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

  /// Probe GET /health and GET /about.json to validate dynamic server URL (MVP-19).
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

  /// POST /api/v1/auth/login with SEC-AUTH HTTP 429 Retry-After parsing.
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
      return pair;
    }
    throw ApiClientException(
      statusCode: res.statusCode,
      message: 'Login failed (${res.statusCode})',
    );
  }

  /// POST /api/v1/auth/register (MVP-07).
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

  /// POST /api/v1/workflows/{workflow_id}/toggle (MVP-19).
  Future<bool> toggleWorkflow(String workflowId) async {
    final res = await _http
        .post(
          Uri.parse('$_cleanBase/api/v1/workflows/$workflowId/toggle'),
          headers: _headers(),
        )
        .timeout(const Duration(seconds: 5));
    return res.statusCode >= 200 && res.statusCode < 300;
  }

  /// DELETE /api/v1/services/{service} (MVP-09).
  Future<bool> disconnectService(String serviceId) async {
    final res = await _http
        .delete(
          Uri.parse('$_cleanBase/api/v1/services/$serviceId'),
          headers: _headers(),
        )
        .timeout(const Duration(seconds: 5));
    return res.statusCode >= 200 && res.statusCode < 300;
  }
}
