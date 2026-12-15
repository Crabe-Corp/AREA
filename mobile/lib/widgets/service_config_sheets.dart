import 'package:flutter/material.dart';

import '../app.dart';
import '../theme/solar_theme.dart';

Future<void> showOAuthConfigSheet(
  BuildContext context, {
  String? serviceId,
  String? displayName,
}) {
  return showModalBottomSheet<void>(
    context: context,
    isScrollControlled: true,
    useSafeArea: true,
    builder: (_) => _OAuthConfigSheet(
      serviceId: serviceId,
      displayName: displayName,
    ),
  );
}

Future<void> showApiCredentialsSheet(
  BuildContext context, {
  required String serviceId,
  required String displayName,
}) {
  return showModalBottomSheet<void>(
    context: context,
    isScrollControlled: true,
    useSafeArea: true,
    builder: (_) => _ApiCredentialsSheet(
      serviceId: serviceId,
      displayName: displayName,
    ),
  );
}

class _OAuthConfigSheet extends StatefulWidget {
  const _OAuthConfigSheet({this.serviceId, this.displayName});

  final String? serviceId;
  final String? displayName;

  @override
  State<_OAuthConfigSheet> createState() => _OAuthConfigSheetState();
}

class _OAuthConfigSheetState extends State<_OAuthConfigSheet> {
  final _slugCtrl = TextEditingController();
  final _nameCtrl = TextEditingController();
  final _clientIdCtrl = TextEditingController();
  final _clientSecretCtrl = TextEditingController();
  final _authorizeUrlCtrl = TextEditingController();
  final _tokenUrlCtrl = TextEditingController();
  final _redirectUriCtrl = TextEditingController();
  final _scopesCtrl = TextEditingController();
  final _extraParamsCtrl = TextEditingController();

  String _tokenAuthMethod = 'body';
  bool _supportsRefresh = false;
  bool _hasClientSecret = false;
  bool _loading = false;
  bool _saving = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    if (widget.serviceId != null) {
      _slugCtrl.text = widget.serviceId!;
    }
    if (widget.displayName != null) {
      _nameCtrl.text = widget.displayName!;
    }
    if (widget.serviceId != null) {
      WidgetsBinding.instance.addPostFrameCallback((_) => _loadExisting());
    }
  }

  @override
  void dispose() {
    _slugCtrl.dispose();
    _nameCtrl.dispose();
    _clientIdCtrl.dispose();
    _clientSecretCtrl.dispose();
    _authorizeUrlCtrl.dispose();
    _tokenUrlCtrl.dispose();
    _redirectUriCtrl.dispose();
    _scopesCtrl.dispose();
    _extraParamsCtrl.dispose();
    super.dispose();
  }

  Future<void> _loadExisting() async {
    final state = AreaAppScope.of(context);
    if (!state.apiClient.hasSession || widget.serviceId == null) return;
    setState(() => _loading = true);
    try {
      final cfg = await state.fetchServiceOAuthConfig(widget.serviceId!);
      if (!mounted || cfg == null) return;
      _nameCtrl.text = cfg['display_name']?.toString() ?? _nameCtrl.text;
      _clientIdCtrl.text = cfg['client_id']?.toString() ?? '';
      _authorizeUrlCtrl.text = cfg['authorize_url']?.toString() ?? '';
      _tokenUrlCtrl.text = cfg['token_url']?.toString() ?? '';
      _redirectUriCtrl.text = cfg['redirect_uri']?.toString() ?? '';
      final scopes = (cfg['scopes'] as List?)?.map((e) => e.toString()) ?? [];
      _scopesCtrl.text = scopes.join(', ');
      final method = cfg['token_auth_method']?.toString() ?? 'body';
      _tokenAuthMethod = method == 'basic_json' ? 'basic_json' : 'body';
      _supportsRefresh = cfg['supports_refresh'] == true;
      _hasClientSecret = cfg['has_client_secret'] == true;
      final extra = cfg['extra_authorize_params'];
      if (extra is Map) {
        _extraParamsCtrl.text =
            extra.entries.map((e) => '${e.key}=${e.value}').join('\n');
      }
      setState(() {});
    } catch (_) {
    } finally {
      if (mounted) setState(() => _loading = false);
    }
  }

  Future<void> _submit() async {
    final state = AreaAppScope.of(context);
    final isFr = state.strings.isFr;
    final slug = _slugCtrl.text.trim().toLowerCase();
    final authorizeUrl = _authorizeUrlCtrl.text.trim();
    final tokenUrl = _tokenUrlCtrl.text.trim();

    if (slug.isEmpty || authorizeUrl.isEmpty || tokenUrl.isEmpty) {
      setState(() {
        _error = isFr
            ? 'Renseignez au minimum l’identifiant, Authorize URL et Token URL.'
            : 'Please fill in at least service slug, Authorize URL and Token URL.';
      });
      return;
    }

    final scopes = _scopesCtrl.text
        .split(RegExp(r'[\s,]+'))
        .map((e) => e.trim())
        .where((e) => e.isNotEmpty)
        .toList();

    final extraParams = <String, String>{};
    for (final line in _extraParamsCtrl.text.split('\n')) {
      final trimmed = line.trim();
      final idx = trimmed.indexOf('=');
      if (idx > 0) {
        final k = trimmed.substring(0, idx).trim();
        final v = trimmed.substring(idx + 1).trim();
        if (k.isNotEmpty) extraParams[k] = v;
      }
    }

    final payload = <String, dynamic>{
      if (_nameCtrl.text.trim().isNotEmpty)
        'display_name': _nameCtrl.text.trim(),
      'authorize_url': authorizeUrl,
      'token_url': tokenUrl,
      if (_redirectUriCtrl.text.trim().isNotEmpty)
        'redirect_uri': _redirectUriCtrl.text.trim(),
      'scopes': scopes,
      'token_auth_method': _tokenAuthMethod,
      'supports_refresh': _supportsRefresh,
      'extra_authorize_params': extraParams,
      if (_clientIdCtrl.text.trim().isNotEmpty)
        'client_id': _clientIdCtrl.text.trim(),
      if (_clientSecretCtrl.text.trim().isNotEmpty)
        'client_secret': _clientSecretCtrl.text.trim(),
    };

    setState(() {
      _saving = true;
      _error = null;
    });

    try {
      await state.saveServiceOAuthConfig(slug, payload);
      if (!mounted) return;
      Navigator.of(context).pop();
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            isFr
                ? 'Configuration OAuth2 enregistrée pour $slug.'
                : 'OAuth2 configuration saved for $slug.',
          ),
        ),
      );
    } catch (e) {
      if (!mounted) return;
      setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final state = AreaAppScope.of(context);
    final isFr = state.strings.isFr;
    final cs = context.cs;
    final solar = context.solar;
    final isNew = widget.serviceId == null;

    return Padding(
      padding: EdgeInsets.only(
        bottom: MediaQuery.of(context).viewInsets.bottom,
      ),
      child: SingleChildScrollView(
        padding: const EdgeInsets.fromLTRB(20, 16, 20, 28),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          mainAxisSize: MainAxisSize.min,
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(
                    isNew
                        ? (isFr
                            ? 'Ajouter un service OAuth2'
                            : 'Add OAuth2 service')
                        : (isFr
                            ? 'Configurer OAuth2 · ${widget.displayName ?? widget.serviceId}'
                            : 'Configure OAuth2 · ${widget.displayName ?? widget.serviceId}'),
                    style: TextStyle(
                      fontSize: 17,
                      fontWeight: FontWeight.w700,
                      color: cs.onSurface,
                    ),
                  ),
                ),
                IconButton(
                  onPressed: () => Navigator.of(context).pop(),
                  icon: const Icon(Icons.close_rounded),
                ),
              ],
            ),
            if (_loading)
              const Padding(
                padding: EdgeInsets.symmetric(vertical: 20),
                child: Center(child: CircularProgressIndicator()),
              )
            else ...[
              const SizedBox(height: 12),
              if (isNew) ...[
                TextField(
                  controller: _slugCtrl,
                  decoration: InputDecoration(
                    labelText: isFr
                        ? 'Identifiant du service (slug)'
                        : 'Service identifier (slug)',
                    hintText: 'spotify, slack, linear',
                  ),
                ),
                const SizedBox(height: 12),
              ],
              TextField(
                controller: _nameCtrl,
                decoration: InputDecoration(
                  labelText: isFr ? 'Nom affiché' : 'Display name',
                  hintText: 'Spotify',
                ),
              ),
              const SizedBox(height: 12),
              TextField(
                controller: _clientIdCtrl,
                decoration: const InputDecoration(
                  labelText: 'Client ID',
                ),
              ),
              const SizedBox(height: 12),
              TextField(
                controller: _clientSecretCtrl,
                obscureText: true,
                decoration: InputDecoration(
                  labelText: _hasClientSecret
                      ? (isFr
                          ? 'Client Secret (déjà configuré, laisser vide pour conserver)'
                          : 'Client Secret (already set, leave empty to keep)')
                      : 'Client Secret (AES-256-GCM)',
                ),
              ),
              const SizedBox(height: 12),
              TextField(
                controller: _authorizeUrlCtrl,
                keyboardType: TextInputType.url,
                decoration: const InputDecoration(
                  labelText: 'Authorize URL',
                  hintText: 'https://provider.com/oauth/authorize',
                ),
              ),
              const SizedBox(height: 12),
              TextField(
                controller: _tokenUrlCtrl,
                keyboardType: TextInputType.url,
                decoration: const InputDecoration(
                  labelText: 'Token URL',
                  hintText: 'https://provider.com/oauth/token',
                ),
              ),
              const SizedBox(height: 12),
              TextField(
                controller: _redirectUriCtrl,
                keyboardType: TextInputType.url,
                decoration: InputDecoration(
                  labelText: isFr
                      ? 'Redirect URI (optionnel)'
                      : 'Redirect URI (optional)',
                  hintText: 'http://localhost:8081/services?service=...',
                ),
              ),
              const SizedBox(height: 12),
              TextField(
                controller: _scopesCtrl,
                decoration: InputDecoration(
                  labelText: isFr
                      ? 'Scopes (séparés par espaces ou virgules)'
                      : 'Scopes (space or comma separated)',
                  hintText: 'repo, read:user',
                ),
              ),
              const SizedBox(height: 12),
              DropdownButtonFormField<String>(
                value: _tokenAuthMethod,
                decoration: InputDecoration(
                  labelText: isFr
                      ? 'Méthode d’envoi au Token Endpoint'
                      : 'Token Endpoint auth method',
                ),
                items: const [
                  DropdownMenuItem(
                    value: 'body',
                    child: Text('Form body (GitHub, Google, standard)'),
                  ),
                  DropdownMenuItem(
                    value: 'basic_json',
                    child: Text('Basic Auth + JSON (Notion, etc.)'),
                  ),
                ],
                onChanged: (v) {
                  if (v != null) setState(() => _tokenAuthMethod = v);
                },
              ),
              const SizedBox(height: 12),
              TextField(
                controller: _extraParamsCtrl,
                maxLines: 3,
                decoration: InputDecoration(
                  labelText: isFr
                      ? 'Paramètres authorize supplémentaires (clé=valeur)'
                      : 'Extra authorize params (key=value per line)',
                  hintText: 'access_type=offline\nprompt=consent',
                ),
              ),
              const SizedBox(height: 8),
              SwitchListTile(
                contentPadding: EdgeInsets.zero,
                value: _supportsRefresh,
                onChanged: (v) => setState(() => _supportsRefresh = v),
                title: Text(
                  isFr
                      ? 'Supporte le refresh_token automatique'
                      : 'Supports automatic refresh_token',
                  style: const TextStyle(fontSize: 13),
                ),
              ),
              if (_error != null) ...[
                const SizedBox(height: 8),
                Text(
                  _error!,
                  style: TextStyle(fontSize: 12, color: solar.error),
                ),
              ],
              const SizedBox(height: 14),
              Row(
                children: [
                  Expanded(
                    child: OutlinedButton(
                      onPressed:
                          _saving ? null : () => Navigator.of(context).pop(),
                      child: Text(isFr ? 'Annuler' : 'Cancel'),
                    ),
                  ),
                  const SizedBox(width: 12),
                  Expanded(
                    flex: 2,
                    child: FilledButton(
                      onPressed: _saving ? null : _submit,
                      child: Text(
                        _saving
                            ? (isFr ? 'Enregistrement…' : 'Saving…')
                            : (isFr
                                ? 'Enregistrer la config OAuth2'
                                : 'Save OAuth2 config'),
                      ),
                    ),
                  ),
                ],
              ),
            ],
          ],
        ),
      ),
    );
  }
}

class _ApiCredentialsSheet extends StatefulWidget {
  const _ApiCredentialsSheet({
    required this.serviceId,
    required this.displayName,
  });

  final String serviceId;
  final String displayName;

  @override
  State<_ApiCredentialsSheet> createState() => _ApiCredentialsSheetState();
}

class _ApiCredentialsSheetState extends State<_ApiCredentialsSheet> {
  final _keyCtrl = TextEditingController(text: 'webhook_url');
  final _valueCtrl = TextEditingController();
  final _extraCtrl = TextEditingController();
  bool _saving = false;
  String? _error;

  @override
  void dispose() {
    _keyCtrl.dispose();
    _valueCtrl.dispose();
    _extraCtrl.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    final state = AreaAppScope.of(context);
    final isFr = state.strings.isFr;
    final creds = <String, String>{};

    final k = _keyCtrl.text.trim();
    final v = _valueCtrl.text.trim();
    if (k.isNotEmpty && v.isNotEmpty) {
      creds[k] = v;
    }

    for (final line in _extraCtrl.text.split('\n')) {
      final trimmed = line.trim();
      final idx = trimmed.indexOf('=');
      if (idx > 0) {
        final ek = trimmed.substring(0, idx).trim();
        final ev = trimmed.substring(idx + 1).trim();
        if (ek.isNotEmpty && ev.isNotEmpty) {
          creds[ek] = ev;
        }
      }
    }

    if (creds.isEmpty) {
      setState(() {
        _error = isFr
            ? 'Renseignez au moins une clé API / token.'
            : 'Please provide at least one API key / token.';
      });
      return;
    }

    setState(() {
      _saving = true;
      _error = null;
    });

    try {
      await state.saveServiceCredentials(widget.serviceId, creds);
      if (!mounted) return;
      Navigator.of(context).pop();
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            isFr
                ? 'Identifiants enregistrés pour ${widget.displayName}.'
                : 'Credentials saved for ${widget.displayName}.',
          ),
        ),
      );
    } catch (e) {
      if (!mounted) return;
      setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final state = AreaAppScope.of(context);
    final isFr = state.strings.isFr;
    final cs = context.cs;
    final solar = context.solar;

    return Padding(
      padding: EdgeInsets.only(
        bottom: MediaQuery.of(context).viewInsets.bottom,
      ),
      child: SingleChildScrollView(
        padding: const EdgeInsets.fromLTRB(20, 16, 20, 28),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          mainAxisSize: MainAxisSize.min,
          children: [
            Row(
              children: [
                Expanded(
                  child: Text(
                    isFr
                        ? 'Clés API · ${widget.displayName}'
                        : 'API keys · ${widget.displayName}',
                    style: TextStyle(
                      fontSize: 17,
                      fontWeight: FontWeight.w700,
                      color: cs.onSurface,
                    ),
                  ),
                ),
                IconButton(
                  onPressed: () => Navigator.of(context).pop(),
                  icon: const Icon(Icons.close_rounded),
                ),
              ],
            ),
            const SizedBox(height: 12),
            TextField(
              controller: _keyCtrl,
              decoration: InputDecoration(
                labelText: isFr ? 'Nom du champ' : 'Credential key',
                hintText: 'webhook_url, bot_token, api_token',
              ),
            ),
            const SizedBox(height: 12),
            TextField(
              controller: _valueCtrl,
              obscureText: true,
              decoration: InputDecoration(
                labelText: isFr ? 'Valeur secrète' : 'Secret value',
              ),
            ),
            const SizedBox(height: 12),
            TextField(
              controller: _extraCtrl,
              maxLines: 3,
              decoration: InputDecoration(
                labelText: isFr
                    ? 'Clés supplémentaires (optionnel, clé=valeur par ligne)'
                    : 'Additional keys (optional, key=value per line)',
                hintText: 'bot_token=...',
              ),
            ),
            if (_error != null) ...[
              const SizedBox(height: 8),
              Text(
                _error!,
                style: TextStyle(fontSize: 12, color: solar.error),
              ),
            ],
            const SizedBox(height: 14),
            Row(
              children: [
                Expanded(
                  child: OutlinedButton(
                    onPressed:
                        _saving ? null : () => Navigator.of(context).pop(),
                    child: Text(isFr ? 'Annuler' : 'Cancel'),
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  flex: 2,
                  child: FilledButton(
                    onPressed: _saving ? null : _submit,
                    child: Text(
                      _saving
                          ? (isFr ? 'Enregistrement…' : 'Saving…')
                          : (isFr ? 'Enregistrer' : 'Save'),
                    ),
                  ),
                ),
              ],
            ),
          ],
        ),
      ),
    );
  }
}
