import 'dart:async';
import 'dart:io';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

import '../app.dart';
import '../services/area_api_client.dart';
import '../theme/solar_theme.dart';
import '../widgets/solar_orbit_mark.dart';
import 'register_screen.dart';
import 'server_config_screen.dart';

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key, this.initialRetryAfterSeconds = 0});

  final int initialRetryAfterSeconds;

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _emailCtrl = TextEditingController();
  final _passCtrl = TextEditingController();
  bool _obscure = true;
  bool _submitting = false;
  int _retryAfter = 0;
  Timer? _countdownTimer;

  @override
  void initState() {
    super.initState();
    if (widget.initialRetryAfterSeconds > 0) {
      _startCooldown(widget.initialRetryAfterSeconds);
    }
  }

  @override
  void dispose() {
    _countdownTimer?.cancel();
    _emailCtrl.dispose();
    _passCtrl.dispose();
    super.dispose();
  }

  void _startCooldown(int seconds) {
    _countdownTimer?.cancel();
    setState(() => _retryAfter = seconds);
    _countdownTimer = Timer.periodic(const Duration(seconds: 1), (timer) {
      if (!mounted) {
        timer.cancel();
        return;
      }
      if (_retryAfter <= 1) {
        timer.cancel();
        setState(() => _retryAfter = 0);
      } else {
        setState(() => _retryAfter -= 1);
      }
    });
  }

  Future<void> _handleLogin() async {
    if (_retryAfter > 0 || _submitting) return;
    final state = AreaAppScope.of(context);
    setState(() => _submitting = true);
    try {
      await state.apiClient.login(
        email: _emailCtrl.text.trim(),
        password: _passCtrl.text,
      );
      if (!mounted) return;
      final email = _emailCtrl.text.trim();
      Navigator.of(context).popUntil((r) => r.isFirst);
      state.signInSuccess(email: email);
    } on RateLimitException catch (e) {
      if (!mounted) return;
      _startCooldown(e.retryAfterSeconds);
    } on ApiClientException catch (e) {
      if (!mounted) return;
      final msg = e.statusCode == 403
          ? (state.strings.isFr
              ? 'Email non vérifié — valide le lien reçu (Mailpit http://localhost:8025).'
              : 'Email not verified — validate the link first.')
          : (e.statusCode == 401
              ? (state.strings.isFr
                  ? 'Email ou mot de passe incorrect.'
                  : 'Invalid email or password.')
              : e.message);
      ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(msg)));
    } catch (_) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            state.strings.isFr
                ? 'Serveur injoignable. Utilisez le mode démo depuis l’écran serveur.'
                : 'Server unreachable. Use demo mode from the server screen.',
          ),
        ),
      );
    } finally {
      if (mounted) setState(() => _submitting = false);
    }
  }

  static const _browserChannel = MethodChannel('area/browser');

  Future<Map<String, String>?> _waitForLoopbackCallback(
    HttpServer server,
    String expectedState,
    bool isFr,
  ) async {
    final completer = Completer<Map<String, String>?>();
    late final StreamSubscription<HttpRequest> sub;
    sub = server.listen((req) async {
      final code = req.uri.queryParameters['code'];
      final cbState = req.uri.queryParameters['state'] ?? expectedState;
      final res = req.response;
      res.statusCode = HttpStatus.ok;
      res.headers.contentType = ContentType.html;
      res.write('''<!doctype html>
<html>
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>SOLAR · AREA</title>
<style>body{font-family:sans-serif;display:flex;align-items:center;justify-content:center;min-height:100vh;margin:0;background:#F4F7FC;color:#172338;text-align:center;padding:24px;}
.card{background:#fff;padding:28px;border-radius:16px;max-width:360px;box-shadow:0 6px 24px rgba(23,35,56,.08);}
a{display:inline-block;margin-top:16px;padding:12px 20px;background:#234B89;color:#fff;text-decoration:none;border-radius:10px;font-weight:600;}</style>
</head>
<body><div class="card">
<h2>${isFr ? 'Connexion réussie' : 'Sign-in successful'}</h2>
<p>${isFr ? 'Retour automatique vers SOLAR…' : 'Returning to SOLAR…'}</p>
<a href="area://auth/callback">${isFr ? 'Ouvrir SOLAR' : 'Open SOLAR'}</a>
</div>
<script>window.location.href="area://auth/callback";</script>
</body></html>''');
      await res.close();
      if (code != null && code.isNotEmpty && !completer.isCompleted) {
        completer.complete({'code': code, 'state': cbState});
        await sub.cancel();
      }
    });

    try {
      return await completer.future.timeout(const Duration(minutes: 2));
    } on TimeoutException {
      await sub.cancel();
      return null;
    }
  }

  Future<void> _handleOidc(String provider) async {
    if (_submitting) return;
    final state = AreaAppScope.of(context);
    final messenger = ScaffoldMessenger.of(context);
    final isFr = state.strings.isFr;
    setState(() => _submitting = true);
    HttpServer? callbackServer;
    try {
      final pkce = PkcePair.generate();
      final authInfo = await state.apiClient.getOidcAuthorizeUrl(
        provider,
        codeChallenge: pkce.codeChallenge,
      );
      final authUri = Uri.tryParse(authInfo.authorizationUrl);
      final rawRedirect = authUri?.queryParameters['redirect_uri'];
      final redirectUri =
          rawRedirect != null ? Uri.tryParse(rawRedirect) : null;
      final port =
          (redirectUri != null && redirectUri.hasPort && redirectUri.port > 0)
              ? redirectUri.port
              : 8081;

      try {
        callbackServer = await HttpServer.bind(
          InternetAddress.loopbackIPv4,
          port,
          shared: true,
        );
      } catch (_) {
        callbackServer = null;
      }

      try {
        await _browserChannel
            .invokeMethod<bool>('openUrl', {'url': authInfo.authorizationUrl});
      } catch (_) {}

      if (callbackServer != null) {
        final result = await _waitForLoopbackCallback(
          callbackServer,
          authInfo.state,
          isFr,
        );
        await callbackServer.close(force: true);
        callbackServer = null;
        if (!mounted) return;
        if (result != null) {
          await state.apiClient.oidcLogin(
            provider,
            code: result['code']!,
            state: result['state']!,
            codeVerifier: pkce.codeVerifier,
          );
          if (!mounted) return;
          Navigator.of(context).popUntil((r) => r.isFirst);
          state.signInSuccess();
          return;
        }
      }

      if (!mounted) return;
      final completed = await showDialog<bool>(
        context: context,
        barrierDismissible: false,
        builder: (_) => _OidcCallbackDialog(
          provider: provider,
          expectedState: authInfo.state,
          isFr: isFr,
          onExchange: (code, cbState) => state.apiClient.oidcLogin(
            provider,
            code: code,
            state: cbState,
            codeVerifier: pkce.codeVerifier,
          ),
        ),
      );
      if (!mounted) return;
      if (completed == true) {
        Navigator.of(context).popUntil((r) => r.isFirst);
        state.signInSuccess();
      }
    } on ApiClientException catch (e) {
      if (!mounted) return;
      final msg = e.statusCode == 501
          ? (isFr
              ? 'OIDC ($provider) non implémenté côté serveur (HTTP 501).'
              : 'OIDC ($provider) not implemented on server (HTTP 501).')
          : (e.statusCode == 503
              ? (isFr
                  ? 'Identifiants OAuth2 ($provider) non configurés sur le serveur (HTTP 503).'
                  : 'OAuth2 ($provider) credentials not configured on server (HTTP 503).')
              : e.message);
      messenger.showSnackBar(SnackBar(content: Text(msg)));
    } catch (_) {
      if (!mounted) return;
      messenger.showSnackBar(
        SnackBar(
          content: Text(
            isFr
                ? 'Serveur injoignable pour OIDC ($provider).'
                : 'Server unreachable for OIDC ($provider).',
          ),
        ),
      );
    } finally {
      await callbackServer?.close(force: true);
      if (mounted) setState(() => _submitting = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final state = AreaAppScope.of(context);
    final s = state.strings;
    final cs = context.cs;
    final solar = context.solar;
    final isRateLimited = _retryAfter > 0;

    return Scaffold(
      appBar: AppBar(
        title: Row(
          children: [
            SolarOrbitMark(color: cs.primary, size: 28),
            const SizedBox(width: 10),
            const Text('SOLAR'),
          ],
        ),
        actions: [
          TextButton(
            onPressed: () => _startCooldown(isRateLimited ? 0 : 42),
            child: Text(isRateLimited ? 'Reset 429' : s.simulate429),
          ),
        ],
      ),
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.fromLTRB(24, 10, 24, 28),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              InkWell(
                borderRadius: BorderRadius.circular(10),
                onTap: () {
                  Navigator.of(context).push(
                    MaterialPageRoute<void>(
                      builder: (_) => const ServerConfigScreen(popOnSave: true),
                    ),
                  );
                },
                child: Container(
                  padding:
                      const EdgeInsets.symmetric(horizontal: 12, vertical: 9),
                  decoration: BoxDecoration(
                    color: solar.accentContainer,
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: Row(
                    children: [
                      Icon(Icons.dns_outlined, size: 16, color: solar.accent),
                      const SizedBox(width: 8),
                      Expanded(
                        child: Text(
                          state.serverUrl,
                          overflow: TextOverflow.ellipsis,
                          style: TextStyle(
                            fontFamily: 'monospace',
                            fontSize: 12,
                            fontWeight: FontWeight.w500,
                            color: cs.onSurface,
                          ),
                        ),
                      ),
                      Text(
                        s.modify,
                        style: TextStyle(
                          fontSize: 12,
                          fontWeight: FontWeight.w700,
                          color: solar.accent,
                        ),
                      ),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 18),
              Text(
                s.loginTitle,
                style: TextStyle(
                  fontSize: 26,
                  fontWeight: FontWeight.w700,
                  color: cs.onSurface,
                ),
              ),
              const SizedBox(height: 6),
              Text(
                s.loginSubtitle,
                style: TextStyle(fontSize: 14, color: solar.secondaryText),
              ),
              if (isRateLimited) ...[
                const SizedBox(height: 16),
                Container(
                  width: double.infinity,
                  padding: const EdgeInsets.all(14),
                  decoration: BoxDecoration(
                    color: cs.surface,
                    borderRadius: BorderRadius.circular(SolarTheme.cardRadius),
                    border: Border.all(color: solar.error, width: 1.5),
                  ),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          Icon(Icons.error_outline_rounded,
                              size: 20, color: solar.error),
                          const SizedBox(width: 8),
                          Expanded(
                            child: Text(
                              s.rateLimitTitle,
                              style: TextStyle(
                                fontSize: 14,
                                fontWeight: FontWeight.w700,
                                color: solar.error,
                              ),
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 6),
                      Text(
                        s.rateLimitDesc,
                        style: TextStyle(
                            fontSize: 12, height: 1.4, color: cs.onSurface),
                      ),
                      const SizedBox(height: 8),
                      Row(
                        children: [
                          Icon(Icons.schedule_rounded,
                              size: 15, color: solar.progress),
                          const SizedBox(width: 6),
                          Text(
                            s.isFr
                                ? 'Réessayer dans ${_retryAfter}s'
                                : 'Retry in ${_retryAfter}s',
                            style: TextStyle(
                              fontFamily: 'monospace',
                              fontSize: 12,
                              fontWeight: FontWeight.w600,
                              color: solar.progress,
                            ),
                          ),
                        ],
                      ),
                    ],
                  ),
                ),
              ],
              const SizedBox(height: 16),
              Text(
                s.emailLabel,
                style: TextStyle(
                  fontSize: 13,
                  fontWeight: FontWeight.w500,
                  color: cs.onSurface,
                ),
              ),
              const SizedBox(height: 6),
              TextField(
                controller: _emailCtrl,
                keyboardType: TextInputType.emailAddress,
                decoration: InputDecoration(
                  hintText: 'nom@exemple.com',
                  prefixIcon: Icon(Icons.mail_outline_rounded,
                      size: 18, color: solar.secondaryText),
                ),
              ),
              const SizedBox(height: 14),
              Text(
                s.passwordLabel,
                style: TextStyle(
                  fontSize: 13,
                  fontWeight: FontWeight.w500,
                  color: cs.onSurface,
                ),
              ),
              const SizedBox(height: 6),
              TextField(
                controller: _passCtrl,
                obscureText: _obscure,
                decoration: InputDecoration(
                  hintText: '••••••••',
                  prefixIcon: Icon(Icons.lock_outline_rounded,
                      size: 18, color: solar.secondaryText),
                  suffixIcon: IconButton(
                    tooltip: _obscure ? 'Show' : 'Hide',
                    onPressed: () => setState(() => _obscure = !_obscure),
                    icon: Icon(
                      _obscure
                          ? Icons.visibility_outlined
                          : Icons.visibility_off_outlined,
                      size: 18,
                      color: solar.secondaryText,
                    ),
                  ),
                ),
              ),
              const SizedBox(height: 18),
              FilledButton(
                onPressed: (isRateLimited || _submitting) ? null : _handleLogin,
                child: Text(
                  isRateLimited ? '${s.signIn} (${_retryAfter}s)' : s.signIn,
                ),
              ),
              const SizedBox(height: 18),
              Row(
                children: [
                  Expanded(
                    child: Divider(color: cs.outline.withValues(alpha: 0.35)),
                  ),
                  Padding(
                    padding: const EdgeInsets.symmetric(horizontal: 10),
                    child: Text(
                      s.oidcDivider,
                      style: TextStyle(
                        fontSize: 11,
                        fontWeight: FontWeight.w500,
                        color: solar.secondaryText,
                      ),
                    ),
                  ),
                  Expanded(
                    child: Divider(color: cs.outline.withValues(alpha: 0.35)),
                  ),
                ],
              ),
              const SizedBox(height: 14),
              OutlinedButton.icon(
                style: OutlinedButton.styleFrom(
                  side: BorderSide(color: cs.outline.withValues(alpha: 0.25)),
                ),
                onPressed: () => _handleOidc('github'),
                icon: _GitHubLogo(size: 18, color: cs.onSurface),
                label: Text(s.continueGithub),
              ),
              const SizedBox(height: 10),
              OutlinedButton.icon(
                style: OutlinedButton.styleFrom(
                  side: BorderSide(color: cs.outline.withValues(alpha: 0.25)),
                ),
                onPressed: () => _handleOidc('google'),
                icon: const _GoogleLogo(size: 18),
                label: Text(s.continueGoogle),
              ),
              const SizedBox(height: 12),
              Row(
                mainAxisAlignment: MainAxisAlignment.center,
                children: [
                  Icon(Icons.verified_user_outlined,
                      size: 14, color: solar.secondaryText),
                  const SizedBox(width: 6),
                  Flexible(
                    child: Text(
                      s.pkceNote,
                      textAlign: TextAlign.center,
                      style: TextStyle(
                        fontSize: 11,
                        color: solar.secondaryText,
                      ),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 16),
              Center(
                child: TextButton(
                  onPressed: () {
                    Navigator.of(context).push(
                      MaterialPageRoute<void>(
                        builder: (_) => const RegisterScreen(),
                      ),
                    );
                  },
                  child: Text(s.noAccountYet),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _GitHubLogo extends StatelessWidget {
  const _GitHubLogo({required this.size, required this.color});

  final double size;
  final Color color;

  @override
  Widget build(BuildContext context) {
    return CustomPaint(
      size: Size.square(size),
      painter: _GitHubLogoPainter(color),
    );
  }
}

class _GitHubLogoPainter extends CustomPainter {
  _GitHubLogoPainter(this.color);

  final Color color;

  @override
  void paint(Canvas canvas, Size size) {
    final sx = size.width / 24.0;
    final sy = size.height / 24.0;
    canvas.save();
    canvas.scale(sx, sy);

    final paint = Paint()
      ..color = color
      ..style = PaintingStyle.fill;

    final path = Path()
      ..moveTo(12, 0.5)
      ..cubicTo(5.37, 0.5, 0, 5.87, 0, 12.5)
      ..cubicTo(0, 17.8, 3.44, 22.3, 8.21, 23.89)
      ..cubicTo(8.81, 24.0, 9.03, 23.63, 9.03, 23.31)
      ..cubicTo(9.03, 23.02, 9.02, 22.27, 9.02, 21.27)
      ..cubicTo(5.67, 22.0, 4.97, 19.66, 4.97, 19.66)
      ..cubicTo(4.42, 18.27, 3.63, 17.9, 3.63, 17.9)
      ..cubicTo(2.54, 17.16, 3.71, 17.17, 3.71, 17.17)
      ..cubicTo(4.92, 17.26, 5.56, 18.41, 5.56, 18.41)
      ..cubicTo(6.63, 20.25, 8.38, 19.72, 9.07, 19.41)
      ..cubicTo(9.18, 18.63, 9.49, 18.1, 9.83, 17.8)
      ..cubicTo(7.16, 17.5, 4.35, 16.46, 4.35, 11.84)
      ..cubicTo(4.35, 10.52, 4.82, 9.45, 5.59, 8.6)
      ..cubicTo(5.47, 8.3, 5.05, 7.07, 5.71, 5.41)
      ..cubicTo(5.71, 5.41, 6.72, 5.09, 9.01, 6.64)
      ..cubicTo(9.97, 6.37, 10.99, 6.24, 12.01, 6.23)
      ..cubicTo(13.03, 6.24, 14.05, 6.37, 15.01, 6.64)
      ..cubicTo(17.3, 5.09, 18.3, 5.41, 18.3, 5.41)
      ..cubicTo(18.96, 7.07, 18.54, 8.3, 18.42, 8.6)
      ..cubicTo(19.19, 9.45, 19.66, 10.52, 19.66, 11.84)
      ..cubicTo(19.66, 16.47, 16.84, 17.49, 14.16, 17.79)
      ..cubicTo(14.59, 18.16, 14.98, 18.89, 14.98, 20.01)
      ..cubicTo(14.98, 21.62, 14.97, 22.91, 14.97, 23.31)
      ..cubicTo(14.97, 23.63, 15.18, 24.01, 15.8, 23.89)
      ..cubicTo(20.56, 22.3, 24, 17.8, 24, 12.5)
      ..cubicTo(24, 5.87, 18.63, 0.5, 12, 0.5)
      ..close();

    canvas.drawPath(path, paint);
    canvas.restore();
  }

  @override
  bool shouldRepaint(covariant _GitHubLogoPainter oldDelegate) =>
      oldDelegate.color != color;
}

class _GoogleLogo extends StatelessWidget {
  const _GoogleLogo({required this.size});

  final double size;

  @override
  Widget build(BuildContext context) {
    return CustomPaint(
      size: Size.square(size),
      painter: _GoogleLogoPainter(),
    );
  }
}

class _GoogleLogoPainter extends CustomPainter {
  @override
  void paint(Canvas canvas, Size size) {
    final stroke = size.width * 0.21;
    final rect = Rect.fromCircle(
      center: Offset(size.width / 2, size.height / 2),
      radius: (size.width - stroke) / 2,
    );

    final paint = Paint()
      ..style = PaintingStyle.stroke
      ..strokeWidth = stroke
      ..strokeCap = StrokeCap.butt;

    paint.color = const Color(0xFFEA4335);
    canvas.drawArc(rect, -2.55, 1.85, false, paint);

    paint.color = const Color(0xFFFBBC05);
    canvas.drawArc(rect, 2.55, 1.18, false, paint);

    paint.color = const Color(0xFF34A853);
    canvas.drawArc(rect, 0.68, 1.87, false, paint);

    paint.color = const Color(0xFF4285F4);
    canvas.drawArc(rect, -0.04, 0.76, false, paint);

    final barPaint = Paint()
      ..color = const Color(0xFF4285F4)
      ..style = PaintingStyle.fill;
    canvas.drawRect(
      Rect.fromLTWH(
        size.width * 0.5,
        size.height * 0.41,
        size.width * 0.46,
        stroke * 0.92,
      ),
      barPaint,
    );
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}

class _OidcCallbackDialog extends StatefulWidget {
  const _OidcCallbackDialog({
    required this.provider,
    required this.expectedState,
    required this.isFr,
    required this.onExchange,
  });

  final String provider;
  final String expectedState;
  final bool isFr;
  final Future<dynamic> Function(String code, String state) onExchange;

  @override
  State<_OidcCallbackDialog> createState() => _OidcCallbackDialogState();
}

class _OidcCallbackDialogState extends State<_OidcCallbackDialog> {
  final _inputCtrl = TextEditingController();
  bool _submitting = false;
  String? _errorText;

  @override
  void dispose() {
    _inputCtrl.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    final raw = _inputCtrl.text.trim();
    if (raw.isEmpty || _submitting) return;
    setState(() {
      _submitting = true;
      _errorText = null;
    });
    final uri = Uri.tryParse(raw);
    final code = uri?.queryParameters['code'] ?? raw;
    final cbState = uri?.queryParameters['state'] ?? widget.expectedState;
    try {
      await widget.onExchange(code, cbState);
      if (!mounted) return;
      Navigator.of(context).pop(true);
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _submitting = false;
        _errorText = widget.isFr
            ? 'Code ou URL de retour invalide.'
            : 'Invalid callback code or URL.';
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: Text(
        widget.isFr
            ? 'Connexion ${widget.provider.toUpperCase()}'
            : '${widget.provider.toUpperCase()} Sign-In',
      ),
      content: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            widget.isFr
                ? 'Validez la connexion dans le navigateur, puis collez l’URL de redirection (ou le code).'
                : 'Complete sign-in in the browser, then paste the redirect URL (or code).',
          ),
          const SizedBox(height: 12),
          TextField(
            controller: _inputCtrl,
            decoration: InputDecoration(
              labelText: widget.isFr
                  ? 'URL de redirection ou code'
                  : 'Redirect URL or code',
              errorText: _errorText,
            ),
          ),
        ],
      ),
      actions: [
        TextButton(
          onPressed:
              _submitting ? null : () => Navigator.of(context).pop(false),
          child: Text(widget.isFr ? 'Annuler' : 'Cancel'),
        ),
        FilledButton(
          onPressed: _submitting ? null : _submit,
          child: Text(widget.isFr ? 'Valider' : 'Continue'),
        ),
      ],
    );
  }
}
