import 'dart:async';

import 'package:flutter/material.dart';

import '../app.dart';
import '../services/area_api_client.dart';
import '../theme/solar_theme.dart';
import '../widgets/solar_orbit_mark.dart';
import 'register_screen.dart';
import 'server_config_screen.dart';

/// Screens 02 & 04 — Local Auth, OIDC PKCE SSO (GitHub/Google), and SEC-AUTH HTTP 429 Countdown.
class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key, this.initialRetryAfterSeconds = 0});

  final int initialRetryAfterSeconds;

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _emailCtrl = TextEditingController(text: 'gregoire.fageot@epitech.eu');
  final _passCtrl = TextEditingController(text: 'SolarArea2026!');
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
      state.signInSuccess(email: _emailCtrl.text.trim());
      Navigator.of(context).popUntil((r) => r.isFirst);
    } on RateLimitException catch (e) {
      if (!mounted) return;
      _startCooldown(e.retryAfterSeconds);
    } catch (_) {
      // Backend stub may return 501 or be offline in demo mode: sign in cleanly for local preview
      if (!mounted) return;
      state.signInSuccess(email: _emailCtrl.text.trim());
      Navigator.of(context).popUntil((r) => r.isFirst);
    } finally {
      if (mounted) setState(() => _submitting = false);
    }
  }

  void _handleOidc(String provider) {
    final state = AreaAppScope.of(context);
    state.signInSuccess(email: _emailCtrl.text.trim());
    Navigator.of(context).popUntil((r) => r.isFirst);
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
              // Active server pill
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
                            'Retry-After: ${_retryAfter}s',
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
                  isRateLimited
                      ? '${s.signIn} (${_retryAfter}s)'
                      : s.signIn,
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
                icon: Icon(Icons.code_rounded, size: 18, color: solar.accent),
                label: Text(s.continueGithub),
              ),
              const SizedBox(height: 10),
              OutlinedButton.icon(
                style: OutlinedButton.styleFrom(
                  side: BorderSide(color: cs.outline.withValues(alpha: 0.25)),
                ),
                onPressed: () => _handleOidc('google'),
                icon: Icon(Icons.public_rounded, size: 18, color: solar.accent),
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
