import { useEffect, useState, type FormEvent } from 'react';
import {
  fetchServiceOAuthConfig,
  saveServiceOAuthConfig,
} from '../../lib/api/client';
import type { OAuthProviderConfigResponse } from '../../types/api';

interface OAuthConfigFormProps {
  /** Existing service slug, or null when adding a brand-new OAuth2 service. */
  serviceSlug: string | null;
  onClose: () => void;
  onSaved?: (config: OAuthProviderConfigResponse) => void;
}

function serializeExtraParams(params: Record<string, string>): string {
  return Object.entries(params)
    .map(([k, v]) => `${k}=${v}`)
    .join('\n');
}

function parseExtraParams(raw: string): Record<string, string> {
  const result: Record<string, string> = {};
  for (const line of raw.split('\n')) {
    const trimmed = line.trim();
    if (!trimmed || !trimmed.includes('=')) continue;
    const idx = trimmed.indexOf('=');
    const key = trimmed.slice(0, idx).trim();
    const val = trimmed.slice(idx + 1).trim();
    if (key) result[key] = val;
  }
  return result;
}

export function OAuthConfigForm({
  serviceSlug,
  onClose,
  onSaved,
}: OAuthConfigFormProps) {
  const isNew = serviceSlug === null;
  const [slug, setSlug] = useState(serviceSlug ?? '');
  const [displayName, setDisplayName] = useState('');
  const [authorizeUrl, setAuthorizeUrl] = useState('');
  const [tokenUrl, setTokenUrl] = useState('');
  const [redirectUri, setRedirectUri] = useState('');
  const [scopesText, setScopesText] = useState('');
  const [tokenAuthMethod, setTokenAuthMethod] = useState<'body' | 'basic_json'>('body');
  const [supportsRefresh, setSupportsRefresh] = useState(false);
  const [extraParamsText, setExtraParamsText] = useState('');
  const [clientId, setClientId] = useState('');
  const [clientSecret, setClientSecret] = useState('');
  const [hasExistingSecret, setHasExistingSecret] = useState(false);
  const [source, setSource] = useState<'db' | 'env' | 'file' | 'none'>('none');

  const [loading, setLoading] = useState(!isNew);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  useEffect(() => {
    if (!serviceSlug) return;
    let active = true;
    setLoading(true);
    setError(null);
    fetchServiceOAuthConfig(serviceSlug)
      .then((cfg) => {
        if (!active) return;
        setSlug(cfg.service);
        setDisplayName(cfg.display_name);
        setAuthorizeUrl(cfg.authorize_url);
        setTokenUrl(cfg.token_url);
        setRedirectUri(cfg.redirect_uri);
        setScopesText(cfg.scopes.join(', '));
        setTokenAuthMethod(cfg.token_auth_method);
        setSupportsRefresh(cfg.supports_refresh);
        setExtraParamsText(serializeExtraParams(cfg.extra_authorize_params));
        setClientId(cfg.client_id);
        setHasExistingSecret(cfg.has_client_secret);
        setSource(cfg.source);
      })
      .catch((err) => {
        if (!active) return;
        setError(err instanceof Error ? err.message : 'Impossible de charger la configuration OAuth2.');
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [serviceSlug]);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setSuccess(null);

    const targetSlug = slug.trim().toLowerCase();
    if (!/^[a-z0-9][a-z0-9_-]{0,63}$/.test(targetSlug)) {
      setError('Identifiant invalide (minuscules, chiffres, "-" ou "_" uniquement).');
      return;
    }

    setSaving(true);
    try {
      const scopes = scopesText
        .replace(/,/g, ' ')
        .split(/\s+/)
        .map((s) => s.trim())
        .filter(Boolean);

      const saved = await saveServiceOAuthConfig(targetSlug, {
        display_name: displayName.trim() || undefined,
        authorize_url: authorizeUrl.trim(),
        token_url: tokenUrl.trim(),
        redirect_uri: redirectUri.trim() || undefined,
        scopes,
        token_auth_method: tokenAuthMethod,
        supports_refresh: supportsRefresh,
        extra_authorize_params: parseExtraParams(extraParamsText),
        client_id: clientId.trim() || undefined,
        client_secret: clientSecret.trim() || undefined,
      });

      setHasExistingSecret(saved.has_client_secret);
      setSource(saved.source);
      setClientSecret('');
      setSuccess(`Configuration OAuth2 enregistrée pour ${saved.display_name}.`);
      onSaved?.(saved);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Échec de l'enregistrement OAuth2.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <section
      className="panel-card"
      aria-label="Configuration OAuth2 du service"
      style={{ marginBottom: 24 }}
    >
      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          gap: 12,
          marginBottom: 16,
        }}
      >
        <div>
          <h3 className="routine-title">
            {isNew
              ? 'Ajouter un service OAuth2'
              : `Configurer OAuth2 — ${displayName || serviceSlug}`}
          </h3>
          {!isNew && (
            <span className="meta-chip" style={{ marginTop: 6, display: 'inline-flex' }}>
              Source active : {source}
            </span>
          )}
        </div>
        <button type="button" className="ghost-btn" onClick={onClose}>
          Fermer
        </button>
      </div>

      {loading ? (
        <p className="routine-trigger">Chargement de la configuration…</p>
      ) : (
        <form onSubmit={handleSubmit}>
          <div
            style={{
              display: 'grid',
              gridTemplateColumns: 'repeat(auto-fit, minmax(240px, 1fr))',
              gap: 14,
            }}
          >
            {isNew && (
              <div className="form-group">
                <label className="form-label" htmlFor="oauth-slug">
                  Identifiant du service (slug)
                </label>
                <input
                  id="oauth-slug"
                  className="form-input"
                  placeholder="ex: spotify, slack, linear"
                  value={slug}
                  onChange={(e) => setSlug(e.target.value)}
                  required
                />
              </div>
            )}

            <div className="form-group">
              <label className="form-label" htmlFor="oauth-display-name">
                Nom affiché
              </label>
              <input
                id="oauth-display-name"
                className="form-input"
                placeholder="ex: Spotify"
                value={displayName}
                onChange={(e) => setDisplayName(e.target.value)}
              />
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="oauth-client-id">
                Client ID
              </label>
              <input
                id="oauth-client-id"
                className="form-input"
                placeholder="Client ID du provider"
                value={clientId}
                onChange={(e) => setClientId(e.target.value)}
              />
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="oauth-client-secret">
                Client Secret {hasExistingSecret ? '(déjà configuré)' : ''}
              </label>
              <input
                id="oauth-client-secret"
                type="password"
                className="form-input"
                placeholder={
                  hasExistingSecret
                    ? '•••••••• (laisser vide pour conserver)'
                    : 'Client Secret (chiffré AES-256-GCM)'
                }
                value={clientSecret}
                onChange={(e) => setClientSecret(e.target.value)}
              />
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="oauth-authorize-url">
                Authorize URL
              </label>
              <input
                id="oauth-authorize-url"
                type="url"
                className="form-input"
                placeholder="https://provider.com/oauth/authorize"
                value={authorizeUrl}
                onChange={(e) => setAuthorizeUrl(e.target.value)}
                required
              />
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="oauth-token-url">
                Token URL
              </label>
              <input
                id="oauth-token-url"
                type="url"
                className="form-input"
                placeholder="https://provider.com/oauth/token"
                value={tokenUrl}
                onChange={(e) => setTokenUrl(e.target.value)}
                required
              />
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="oauth-redirect-uri">
                Redirect URI (optionnel)
              </label>
              <input
                id="oauth-redirect-uri"
                type="url"
                className="form-input"
                placeholder="http://localhost:8081/services?service=..."
                value={redirectUri}
                onChange={(e) => setRedirectUri(e.target.value)}
              />
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="oauth-scopes">
                Scopes (séparés par espaces ou virgules)
              </label>
              <input
                id="oauth-scopes"
                className="form-input"
                placeholder="repo, read:user"
                value={scopesText}
                onChange={(e) => setScopesText(e.target.value)}
              />
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="oauth-auth-method">
                Méthode d&apos;envoi au Token Endpoint
              </label>
              <select
                id="oauth-auth-method"
                className="form-select"
                value={tokenAuthMethod}
                onChange={(e) =>
                  setTokenAuthMethod(e.target.value as 'body' | 'basic_json')
                }
              >
                <option value="body">Form body (GitHub, Google, standard)</option>
                <option value="basic_json">HTTP Basic + JSON (Notion)</option>
              </select>
            </div>
          </div>

          <div className="form-group" style={{ marginTop: 12 }}>
            <label className="form-label" htmlFor="oauth-extra-params">
              Paramètres authorize supplémentaires (un par ligne : clé=valeur)
            </label>
            <textarea
              id="oauth-extra-params"
              className="form-input"
              rows={2}
              placeholder={'access_type=offline\nprompt=consent'}
              value={extraParamsText}
              onChange={(e) => setExtraParamsText(e.target.value)}
            />
          </div>

          <label
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              gap: 8,
              marginTop: 8,
              cursor: 'pointer',
            }}
          >
            <input
              type="checkbox"
              checked={supportsRefresh}
              onChange={(e) => setSupportsRefresh(e.target.checked)}
            />
            <span>Supporte le refresh_token automatique</span>
          </label>

          {error && (
            <p className="status-badge is-error" style={{ marginTop: 12, display: 'block' }}>
              {error}
            </p>
          )}
          {success && (
            <p className="status-badge is-success" style={{ marginTop: 12, display: 'block' }}>
              {success}
            </p>
          )}

          <div style={{ display: 'flex', gap: 12, marginTop: 16 }}>
            <button type="submit" className="primary-btn" disabled={saving}>
              {saving ? 'Enregistrement…' : 'Enregistrer la config OAuth2'}
            </button>
            <button type="button" className="ghost-btn" onClick={onClose}>
              Annuler
            </button>
          </div>
        </form>
      )}
    </section>
  );
}
