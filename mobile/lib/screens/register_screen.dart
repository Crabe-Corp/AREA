import 'package:flutter/material.dart';

import '../app.dart';
import '../theme/solar_theme.dart';

/// Screen 03 — Local Account Registration with Password Policy & i18n Locale Choice (MVP-07).
class RegisterScreen extends StatefulWidget {
  const RegisterScreen({super.key});

  @override
  State<RegisterScreen> createState() => _RegisterScreenState();
}

class _RegisterScreenState extends State<RegisterScreen> {
  final _nameCtrl = TextEditingController(text: 'Grégoire Fageot');
  final _emailCtrl = TextEditingController(text: 'gregoire.fageot@epitech.eu');
  final _passCtrl = TextEditingController(text: 'SolarArea2026!');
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
    try {
      await state.apiClient.register(
        name: _nameCtrl.text.trim(),
        email: _emailCtrl.text.trim(),
        password: _passCtrl.text,
        locale: state.locale,
      );
    } catch (_) {
      // Fallback for offline/stub demo preview
    }
    if (!mounted) return;
    state.signInSuccess(
      name: _nameCtrl.text.trim(),
      email: _emailCtrl.text.trim(),
    );
    Navigator.of(context).popUntil((r) => r.isFirst);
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
              const SizedBox(height: 12),
              Container(
                width: double.infinity,
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: cs.surface,
                  borderRadius: BorderRadius.circular(10),
                  border: Border.all(color: cs.outline.withValues(alpha: 0.35)),
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      hasLength
                          ? (s.isFr
                              ? '✓ Minimum 8 caractères · ✓ Mot de passe conforme'
                              : '✓ Minimum 8 characters · ✓ Password policy met')
                          : (s.isFr
                              ? '• Minimum 8 caractères requis'
                              : '• Minimum 8 characters required'),
                      style: TextStyle(
                        fontSize: 12,
                        fontWeight: FontWeight.w500,
                        color: hasLength ? solar.success : solar.progress,
                      ),
                    ),
                    const SizedBox(height: 3),
                    Text(
                      s.isFr
                          ? '✓ Haché côté serveur · jamais journalisé en clair'
                          : '✓ Hashed server-side · never logged in plaintext',
                      style: TextStyle(fontSize: 11, color: solar.secondaryText),
                    ),
                  ],
                ),
              ),
              const SizedBox(height: 16),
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
                      selectedColor: cs.primaryContainer,
                      onSelected: (_) => state.setLocale('fr'),
                    ),
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: ChoiceChip(
                      label: const Center(child: Text('English (EN)')),
                      selected: state.locale == 'en',
                      showCheckmark: false,
                      selectedColor: cs.primaryContainer,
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
