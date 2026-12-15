import { useState } from 'react';

export interface WebhookConfigValue {
  path: string;
  method: 'POST' | 'GET' | 'PUT';
  auth: 'none' | 'header_secret' | 'hmac_sha256';
}

export function parseWebhookTarget(raw: string): WebhookConfigValue {
  if (raw) {
    try {
      const parsed = JSON.parse(raw) as Partial<WebhookConfigValue>;
      if (parsed && typeof parsed.path === 'string' && parsed.path.trim()) {
        return {
          path: parsed.path.trim(),
          method: parsed.method === 'GET' || parsed.method === 'PUT' ? parsed.method : 'POST',
          auth:
            parsed.auth === 'header_secret' || parsed.auth === 'hmac_sha256'
              ? parsed.auth
              : 'none',
        };
      }
    } catch {
      // Plain path fallback
      return { path: raw.trim(), method: 'POST', auth: 'none' };
    }
  }
  return {
    path: typeof crypto !== 'undefined' && crypto.randomUUID ? crypto.randomUUID() : 'webhook-1',
    method: 'POST',
    auth: 'none',
  };
}

export function serializeWebhookTarget(cfg: WebhookConfigValue): string {
  return JSON.stringify(cfg);
}

interface WebhookTriggerInspectorProps {
  value: string;
  locale: 'fr' | 'en';
  onChange: (serialized: string) => void;
}

export function WebhookTriggerInspector({
  value,
  locale,
  onChange,
}: WebhookTriggerInspectorProps) {
  const isEn = locale === 'en';
  const cfg = parseWebhookTarget(value);
  const [urlTab, setUrlTab] = useState<'test' | 'prod'>('prod');
  const [copied, setCopied] = useState(false);

  const origin =
    typeof window !== 'undefined' && window.location?.origin
      ? window.location.origin
      : 'http://localhost:8081';

  const fullUrl =
    urlTab === 'test'
      ? `${origin}/api/v1/webhooks/custom/${cfg.path}`
      : `${origin}/api/v1/webhooks/webhook/${cfg.path}`;

  function update(patch: Partial<WebhookConfigValue>) {
    onChange(serializeWebhookTarget({ ...cfg, ...patch }));
  }

  async function copyUrl() {
    try {
      await navigator.clipboard.writeText(fullUrl);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1800);
    } catch {
      setCopied(false);
    }
  }

  return (
    <div style={{ display: 'grid', gap: 14 }}>
      <div className="studio-field-section" style={{ marginBottom: 0 }}>
        <span className="form-label" style={{ color: 'var(--color-primary)' }}>
          {isEn ? 'Webhook URLs' : 'URLs du Webhook'}
        </span>

        <div style={{ display: 'inline-flex', gap: 6, marginBottom: 8 }}>
          <button
            type="button"
            className={urlTab === 'test' ? 'secondary-btn' : 'ghost-btn'}
            style={{ padding: '5px 10px', fontSize: 12 }}
            onClick={() => setUrlTab('test')}
          >
            Test URL
          </button>
          <button
            type="button"
            className={urlTab === 'prod' ? 'secondary-btn' : 'ghost-btn'}
            style={{ padding: '5px 10px', fontSize: 12 }}
            onClick={() => setUrlTab('prod')}
          >
            Production URL
          </button>
        </div>

        <button
          type="button"
          onClick={() => void copyUrl()}
          title={isEn ? 'Click to copy URL' : "Cliquer pour copier l'URL"}
          style={{
            width: '100%',
            display: 'flex',
            alignItems: 'center',
            gap: 8,
            padding: '10px 12px',
            borderRadius: 10,
            border: '1px solid var(--color-outline-soft)',
            background: 'var(--color-surface-elevated, rgba(255,255,255,0.04))',
            color: 'var(--color-on-surface)',
            cursor: 'pointer',
            textAlign: 'left',
          }}
        >
          <span
            style={{
              padding: '2px 7px',
              borderRadius: 6,
              fontSize: 11,
              fontWeight: 700,
              background: 'var(--color-primary-container)',
              color: 'var(--color-on-primary-container)',
              flexShrink: 0,
            }}
          >
            {cfg.method}
          </span>
          <code style={{ fontSize: 11.5, wordBreak: 'break-all', flex: 1 }}>{fullUrl}</code>
          <span style={{ fontSize: 11, color: 'var(--color-primary)', flexShrink: 0 }}>
            {copied ? '✓' : isEn ? 'Copy' : 'Copier'}
          </span>
        </button>
      </div>

      <div className="studio-field-section" style={{ marginBottom: 0 }}>
        <label className="form-label" htmlFor="wh-method">
          {isEn ? 'HTTP Method' : 'Méthode HTTP'}
        </label>
        <select
          id="wh-method"
          className="form-select"
          value={cfg.method}
          onChange={(e) => update({ method: e.target.value as WebhookConfigValue['method'] })}
        >
          <option value="POST">POST</option>
          <option value="GET">GET</option>
          <option value="PUT">PUT</option>
        </select>
      </div>

      <div className="studio-field-section" style={{ marginBottom: 0 }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 4 }}>
          <label className="form-label" htmlFor="wh-path" style={{ margin: 0 }}>
            {isEn ? 'Path' : 'Chemin (Path)'}
          </label>
          <button
            type="button"
            className="ghost-btn"
            style={{ padding: '2px 8px', fontSize: 11 }}
            onClick={() =>
              update({
                path:
                  typeof crypto !== 'undefined' && crypto.randomUUID
                    ? crypto.randomUUID()
                    : `wh-${Date.now()}`,
              })
            }
          >
            ↻ {isEn ? 'Regenerate' : 'Régénérer'}
          </button>
        </div>
        <input
          id="wh-path"
          className="form-input"
          value={cfg.path}
          onChange={(e) => update({ path: e.target.value })}
        />
      </div>

      <div className="studio-field-section" style={{ marginBottom: 0 }}>
        <label className="form-label" htmlFor="wh-auth">
          {isEn ? 'Authentication' : 'Authentification'}
        </label>
        <select
          id="wh-auth"
          className="form-select"
          value={cfg.auth}
          onChange={(e) => update({ auth: e.target.value as WebhookConfigValue['auth'] })}
        >
          <option value="none">{isEn ? 'None' : 'Aucune'}</option>
          <option value="header_secret">Header Secret (X-Webhook-Secret)</option>
          <option value="hmac_sha256">HMAC-SHA256 (X-Hub-Signature-256)</option>
        </select>
      </div>
    </div>
  );
}
