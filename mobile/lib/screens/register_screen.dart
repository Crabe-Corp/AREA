import 'package:flutter/material.dart';

import '../app.dart';
import '../services/area_api_client.dart';
import '../theme/solar_theme.dart';

class RegisterScreen extends StatefulWidget {
  const RegisterScreen({super.key});

  @override
  State<RegisterScreen> createState() => _RegisterScreenState();
}

class _RegisterScreenState extends State<RegisterScreen> {
  final _nameCtrl = TextEditingController();
  final _emailCtrl = TextEditingController();
  final _passCtrl = TextEditingController();
  bool _obscure = true;

  @override
  void dispose() {
    _nameCtrl.dispose();
    _emailCtrl.dispose();
    _passCtrl.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    final state = AreaAppScope.of(context);
    final s = state.strings;
    final email = _emailCtrl.text.trim();
    final name = _nameCtrl.text.trim();
    final password = _passCtrl.text;

    try {
      await state.apiClient.register(
        name: name,
        email: email,
        password: password,
        locale: state.locale,
      );
      if (!mounted) return;
      await _showVerificationDialog(
        email: email,
        password: password,
        isFr: s.isFr,
      );
      return;
    } on ApiClientException catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(e.message)),
      );
      return;
    } on RateLimitException catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(e.message)),
      );
      return;
    } catch (_) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            s.isFr
                ? 'Serveur injoignable. Utilisez le mode démo depuis l’écran serveur.'
                : 'Server unreachable. Use demo mode from the server screen.',
          ),
        ),
      );
    }
  }

  Future<void> _showVerificationDialog({
    required String email,
    required String password,
    required bool isFr,
  }) async {
    final state = AreaAppScope.of(context);
    final verified = await showDialog<bool>(
      context: context,
      barrierDismissible: false,
      builder: (_) => _VerificationDialog(
        isFr: isFr,
        onVerify: state.apiClient.verifyEmail,
      ),
    );
    if (!mounted) return;

    if (verified == true) {
      try {
        await state.apiClient.login(email: email, password: password);
        if (!mounted) return;
        final name = _nameCtrl.text.trim();
        Navigator.of(context).popUntil((r) => r.isFirst);
        state.signInSuccess(name: name, email: email);
        return;
      } catch (_) {}
    }
    Navigator.of(context).pop();
  }

  @override
  Widget build(BuildContext context) {
    final state = AreaAppScope.of(context);
    final s = state.strings;
    final cs = context.cs;
    final solar = context.solar;
    final hasLength = _passCtrl.text.length >= 8;

    return Scaffold(
      appBar: AppBar(title: Text(s.createAccount)),
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.fromLTRB(24, 8, 24, 28),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                s.registerSubtitle,
                style: TextStyle(
                  fontSize: 14,
                  height: 1.45,
                  color: solar.secondaryText,
                ),
              ),
              const SizedBox(height: 16),
              Text(s.fullNameLabel,
                  style: TextStyle(
                      fontSize: 13,
                      fontWeight: FontWeight.w500,
                      color: cs.onSurface)),
              const SizedBox(height: 6),
              TextField(
                controller: _nameCtrl,
                decoration: InputDecoration(
                  prefixIcon: Icon(Icons.person_outline_rounded,
                      size: 18, color: solar.secondaryText),
                ),
              ),
              const SizedBox(height: 14),
              Text(s.emailLabel,
                  style: TextStyle(
                      fontSize: 13,
                      fontWeight: FontWeight.w500,
                      color: cs.onSurface)),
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
              Text(s.passwordLabel,
                  style: TextStyle(
                      fontSize: 13,
                      fontWeight: FontWeight.w500,
                      color: cs.onSurface)),
              const SizedBox(height: 6),
              TextField(
                controller: _passCtrl,
                obscureText: _obscure,
                onChanged: (_) => setState(() {}),
                decoration: InputDecoration(
                  prefixIcon: Icon(Icons.lock_outline_rounded,
                      size: 18, color: solar.secondaryText),
                  suffixIcon: IconButton(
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
              const SizedBox(height: 10),
              Text(
                hasLength
                    ? (s.isFr
                        ? '✓ Minimum 8 caractères · haché côté serveur'
                        : '✓ Minimum 8 characters · hashed server-side')
                    : (s.isFr
                        ? '• Minimum 8 caractères requis'
                        : '• Minimum 8 characters required'),
                style: TextStyle(
                  fontSize: 12,
                  fontWeight: FontWeight.w500,
                  color: hasLength ? solar.success : solar.progress,
                ),
              ),
              const SizedBox(height: 18),
              Text(
                s.langTitle,
                style: TextStyle(
                    fontSize: 13,
                    fontWeight: FontWeight.w500,
                    color: cs.onSurface),
              ),
              const SizedBox(height: 8),
              Row(
                children: [
                  Expanded(
                    child: ChoiceChip(
                      label: const Center(child: Text('Français (FR)')),
                      selected: state.locale == 'fr',
                      showCheckmark: false,
                      selectedColor: solar.accentContainer,
                      backgroundColor: cs.surface,
                      side: BorderSide(
                        color: state.locale == 'fr'
                            ? solar.accent
                            : cs.outline.withValues(alpha: 0.25),
                      ),
                      onSelected: (_) => state.setLocale('fr'),
                    ),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: ChoiceChip(
                      label: const Center(child: Text('English (EN)')),
                      selected: state.locale == 'en',
                      showCheckmark: false,
                      selectedColor: solar.accentContainer,
                      backgroundColor: cs.surface,
                      side: BorderSide(
                        color: state.locale == 'en'
                            ? solar.accent
                            : cs.outline.withValues(alpha: 0.25),
                      ),
                      onSelected: (_) => state.setLocale('en'),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 20),
              FilledButton(
                onPressed: hasLength ? _submit : null,
                child: Text(s.createMyAccount),
              ),
              const SizedBox(height: 12),
              Center(
                child: TextButton(
                  onPressed: () => Navigator.of(context).pop(),
                  child: Text(s.alreadyRegistered),
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _VerificationDialog extends StatefulWidget {
  const _VerificationDialog({
    required this.isFr,
    required this.onVerify,
  });

  final bool isFr;
  final Future<bool> Function(String token) onVerify;

  @override
  State<_VerificationDialog> createState() => _VerificationDialogState();
}

class _VerificationDialogState extends State<_VerificationDialog> {
  final _tokenCtrl = TextEditingController();
  bool _submitting = false;
  String? _errorText;

  @override
  void dispose() {
    _tokenCtrl.dispose();
    super.dispose();
  }

  Future<void> _verify() async {
    final raw = _tokenCtrl.text.trim();
    if (raw.isEmpty || _submitting) return;
    setState(() {
      _submitting = true;
      _errorText = null;
    });
    final parsedToken = Uri.tryParse(raw)?.queryParameters['token'] ?? raw;
    final ok = await widget.onVerify(parsedToken);
    if (!mounted) return;
    if (ok) {
      Navigator.of(context).pop(true);
    } else {
      setState(() {
        _submitting = false;
        _errorText = widget.isFr
            ? 'Token invalide ou expiré'
            : 'Invalid or expired token';
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return AlertDialog(
      title: Text(
        widget.isFr ? 'Vérification requise' : 'Verification required',
      ),
      content: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            widget.isFr
                ? 'Compte créé ! Récupère le token dans Mailpit (http://localhost:8025) ou colle le lien de l’email.'
                : 'Account created! Grab the token from Mailpit (http://localhost:8025) or paste the email link.',
          ),
          const SizedBox(height: 12),
          TextField(
            controller: _tokenCtrl,
            decoration: InputDecoration(
              labelText: widget.isFr
                  ? 'Token ou lien de vérification'
                  : 'Verification token or link',
              errorText: _errorText,
            ),
          ),
        ],
      ),
      actions: [
        TextButton(
          onPressed:
              _submitting ? null : () => Navigator.of(context).pop(false),
          child: Text(widget.isFr ? 'Aller à la connexion' : 'Go to login'),
        ),
        FilledButton(
          onPressed: _submitting ? null : _verify,
          child: Text(
            widget.isFr ? 'Valider & connecter' : 'Verify & sign in',
          ),
        ),
      ],
    );
  }
}
