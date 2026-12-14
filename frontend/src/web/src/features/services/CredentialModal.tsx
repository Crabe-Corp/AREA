import { useEffect, useState, type FormEvent } from 'react';
import { ServiceGlyph } from '../../components/ui/Icons';
import { formatServiceLabel, resolveServiceIcon } from '../../data/seedData';
import { useI18n } from '../../i18n';
import { createCredential, updateCredential } from '../../lib/api/client';
import type { CredentialSummary } from '../../types/api';

interface CredentialFieldSpec {
  key: string;
  label: string;
  type: 'text' | 'password' | 'url' | 'select';
  placeholder?: string;
  required?: boolean;
  hint?: string;
  options?: { value: string; label: string }[];
}

export const DOCS_BASE_URL = 'https://crabe-corp.github.io/AREA/credentials';

export function getCredentialDocsUrl(service: string): string {
  const known = new Set(['github', 'discord', 'jenkins', 'ai', 'google', 'notion']);
  return known.has(service) ? `${DOCS_BASE_URL}/${service}/` : `${DOCS_BASE_URL}/overview/`;
}

type DiscordMode = 'webhook' | 'bot';

const DISCORD_WEBHOOK_FIELDS: CredentialFieldSpec[] = [
  {
    key: 'webhook_url',
    label: 'Webhook URL Discord',
    type: 'url',
    placeholder: 'https://discord.com/api/webhooks/123456789/abcdef…',
    required: true,
    hint: 'Paramètres du salon → Intégrations → Webhooks → Copier l’URL. Idéal pour envoyer des messages.',
  },
];

const DISCORD_BOT_FIELDS: CredentialFieldSpec[] = [
  {
    key: 'bot_token',
    label: 'Bot Token Discord',
    type: 'password',
    placeholder: 'MTIzNDU2Nzg5…',
    required: true,
    hint: 'Discord Developer Portal → Bot → Token (active « Message Content Intent » pour écouter les messages).',
  },
];

const SERVICE_CREDENTIAL_SCHEMAS: Record<string, CredentialFieldSpec[]> = {
  ai: [
    {
      key: 'provider',
      label: 'Fournisseur LLM',
      type: 'select',
      required: true,
      options: [
        { value: 'gemini', label: 'Google Gemini' },
        { value: 'anthropic', label: 'Claude (Anthropic)' },
        { value: 'openai', label: 'ChatGPT (OpenAI)' },
        { value: 'openai_compatible', label: 'OpenAI-compatible (Groq, Mistral, OpenRouter, Ollama…)' },
      ],
    },
    {
      key: 'api_key',
      label: 'Clé API personnelle',
      type: 'password',
      placeholder: 'AIza… / sk-ant-… / sk-…',
      required: true,
    },
    {
      key: 'model',
      label: 'Modèle par défaut (optionnel)',
      type: 'text',
      placeholder: 'gemini-2.5-flash / claude-sonnet-4-5-20250929 / gpt-4o-mini',
    },
    {
      key: 'base_url',
      label: 'URL de base API (optionnel — OpenAI-compatible)',
      type: 'url',
      placeholder: 'https://api.groq.com/openai/v1',
    },
  ],
  jenkins: [
    {
      key: 'base_url',
      label: "URL de l'instance Jenkins",
      type: 'url',
      placeholder: 'https://jenkins.example.com',
      required: true,
    },
    {
      key: 'username',
      label: "Nom d'utilisateur Jenkins",
      type: 'text',
      placeholder: 'admin',
      required: true,
    },
    {
      key: 'api_token',
      label: 'API Token Jenkins',
      type: 'password',
      placeholder: 'Token généré dans Jenkins → Configure → API Token',
      required: true,
    },
  ],
  github: [
    {
      key: 'access_token',
      label: 'Personal Access Token (PAT)',
      type: 'password',
      placeholder: 'ghp_… ou github_pat_…',
      required: true,
      hint: 'Requis pour accéder à tous les nœuds GitHub du Studio (scopes recommandés : repo, read:user).',
    },
  ],
  notion: [
    {
      key: 'api_token',
      label: 'Internal Integration Secret',
      type: 'password',
      placeholder: 'ntn_… ou secret_…',
      required: true,
      hint: 'Crée une intégration sur notion.so/my-integrations puis partage la base/page avec elle.',
    },
  ],
};

const DEFAULT_FIELDS: CredentialFieldSpec[] = [
  { key: 'api_token', label: 'API Token / Key', type: 'password', placeholder: "Token d'accès", required: true },
  { key: 'base_url', label: "URL de l'instance (optionnel)", type: 'url', placeholder: 'https://…' },
];

const SELECTABLE_SERVICES = ['discord', 'github', 'jenkins', 'ai', 'notion', 'google'];

interface CredentialModalProps {
  /** Lock modal to a specific service (e.g. when opened from a Workflow Studio node). */
  lockedService?: string;
  /** Existing credential to edit/rename/rotate. */
  editing?: CredentialSummary | null;
  onClose: () => void;
  onSaved: (credential: CredentialSummary) => void;
}

function detectDiscordMode(editing?: CredentialSummary | null): DiscordMode {
  if (!editing) return 'webhook';
  if (editing.scopes.includes('bot_token') && !editing.scopes.includes('webhook_url')) {
    return 'bot';
  }
  return 'webhook';
}

export function CredentialModal({
  lockedService,
  editing,
  onClose,
  onSaved,
}: CredentialModalProps) {
  const { locale } = useI18n();
  const [service, setService] = useState(editing?.service ?? lockedService ?? 'discord');
  const [discordMode, setDiscordMode] = useState<DiscordMode>(() => detectDiscordMode(editing));
  const [label, setLabel] = useState(editing?.label ?? '');
  const [values, setValues] = useState<Record<string, string>>(() => {
    const init: Record<string, string> = {};
    if (editing?.metadata) {
      for (const [k, v] of Object.entries(editing.metadata)) {
        init[k] = v;
      }
    }
    if ((editing?.service ?? lockedService ?? 'discord') === 'ai' && !init.provider) {
      init.provider = 'gemini';
    }
    return init;
  });
  const [showSecrets, setShowSecrets] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fields =
    service === 'discord'
      ? discordMode === 'bot'
        ? DISCORD_BOT_FIELDS
        : DISCORD_WEBHOOK_FIELDS
      : (SERVICE_CREDENTIAL_SCHEMAS[service] ?? DEFAULT_FIELDS);

  const displayName = formatServiceLabel(service, locale);
  const docsUrl = getCredentialDocsUrl(service);

  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if (e.key === 'Escape') onClose();
    }
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [onClose]);

  function handleServiceChange(nextService: string) {
    setService(nextService);
    setDiscordMode('webhook');
    setValues(nextService === 'ai' ? { provider: 'gemini' } : {});
    setError(null);
  }

  function handleDiscordModeChange(nextMode: DiscordMode) {
    setDiscordMode(nextMode);
    setValues({});
    setError(null);
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);

    const trimmedLabel = label.trim() || `${displayName} Credential`;
    const cleaned: Record<string, string> = {};
    for (const field of fields) {
      const val = (values[field.key] ?? '').trim();
      if (val) cleaned[field.key] = val;
    }

    if (!editing) {
      for (const field of fields) {
        if (field.required && !cleaned[field.key]) {
          setError(`Le champ « ${field.label} » est obligatoire.`);
          return;
        }
      }
      if (Object.keys(cleaned).length === 0) {
        setError('Renseigne au moins un champ de connexion.');
        return;
      }
    }

    setSaving(true);
    try {
      const saved = editing
        ? await updateCredential(editing.id, {
            label: trimmedLabel,
            ...(Object.keys(cleaned).length > 0 ? { credentials: cleaned } : {}),
          })
        : await createCredential({
            service,
            label: trimmedLabel,
            credentials: cleaned,
          });
      onSaved(saved);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Échec de l'enregistrement du credential.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label={`Connexion ${displayName}`}
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
      style={{
        position: 'fixed',
        inset: 0,
        zIndex: 1000,
        background: 'rgba(10, 14, 24, 0.72)',
        backdropFilter: 'blur(6px)',
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'center',
        padding: 20,
      }}
    >
      <div
        className="panel-card"
        style={{
          width: '100%',
          maxWidth: 560,
          maxHeight: '90vh',
          overflowY: 'auto',
          margin: 0,
          boxShadow: '0 24px 64px rgba(0,0,0,0.45)',
        }}
      >
        <div
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            gap: 12,
            marginBottom: 14,
          }}
        >
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <div className="icon-badge">
              <ServiceGlyph name={resolveServiceIcon(service)} />
            </div>
            <div>
              <h3 className="routine-title" style={{ margin: 0 }}>
                {editing ? `Modifier « ${editing.label} »` : `Nouvelle connexion · ${displayName}`}
              </h3>
              <p className="routine-trigger" style={{ margin: '2px 0 0', fontSize: 12 }}>
                Chiffré AES-256-GCM en base · jamais renvoyé en clair
              </p>
            </div>
          </div>
          <button type="button" className="ghost-btn" onClick={onClose}>
            Fermer
          </button>
        </div>

        <div
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            gap: 10,
            padding: '10px 12px',
            borderRadius: 10,
            border: '1px solid var(--color-outline-soft)',
            background: 'rgba(59, 130, 246, 0.06)',
            marginBottom: 16,
            fontSize: 12.5,
          }}
        >
          <span style={{ color: 'var(--color-secondary-text)' }}>
            Besoin d’aide pour créer ou récupérer cette clé ?
          </span>
          <a
            href={docsUrl}
            target="_blank"
            rel="noopener noreferrer"
            style={{
              color: 'var(--color-primary)',
              fontWeight: 600,
              textDecoration: 'none',
              whiteSpace: 'nowrap',
            }}
          >
            Guide {displayName} ↗
          </a>
        </div>

        <form onSubmit={handleSubmit} style={{ display: 'grid', gap: 14 }}>
          {!lockedService && !editing && (
            <div className="form-group" style={{ marginBottom: 0 }}>
              <label className="form-label" htmlFor="cred-modal-service">
                Service
              </label>
              <select
                id="cred-modal-service"
                className="form-input"
                value={service}
                onChange={(e) => handleServiceChange(e.target.value)}
              >
                {SELECTABLE_SERVICES.map((s) => (
                  <option key={s} value={s}>
                    {formatServiceLabel(s, locale)}
                  </option>
                ))}
              </select>
            </div>
          )}

          {service === 'discord' && (
            <div className="form-group" style={{ marginBottom: 0 }}>
              <span className="form-label">Type de connexion Discord</span>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8 }}>
                <button
                  type="button"
                  className={discordMode === 'webhook' ? 'secondary-btn' : 'ghost-btn'}
                  style={{
                    justifyContent: 'center',
                    border:
                      discordMode === 'webhook'
                        ? '1px solid var(--color-primary)'
                        : '1px solid var(--color-outline-soft)',
                  }}
                  onClick={() => handleDiscordModeChange('webhook')}
                >
                  Webhook (envoi)
                </button>
                <button
                  type="button"
                  className={discordMode === 'bot' ? 'secondary-btn' : 'ghost-btn'}
                  style={{
                    justifyContent: 'center',
                    border:
                      discordMode === 'bot'
                        ? '1px solid var(--color-primary)'
                        : '1px solid var(--color-outline-soft)',
                  }}
                  onClick={() => handleDiscordModeChange('bot')}
                >
                  Bot Discord (écoute + actions)
                </button>
              </div>
              <p className="form-hint">
                {discordMode === 'webhook'
                  ? 'Un Webhook poste des messages dans un salon précis sans créer de Bot.'
                  : 'Un Bot Token est requis pour les déclencheurs (nouveau message) et actions avancées.'}
              </p>
            </div>
          )}

          <div className="form-group" style={{ marginBottom: 0 }}>
            <label className="form-label" htmlFor="cred-modal-label">
              Nom de la connexion
            </label>
            <input
              id="cred-modal-label"
              type="text"
              className="form-input"
              placeholder={
                service === 'ai'
                  ? 'Ex. Gemini Perso, Claude Work…'
                  : service === 'jenkins'
                    ? 'Ex. Jenkins Prod, CI CrabeCorp…'
                    : service === 'discord'
                      ? discordMode === 'webhook'
                        ? 'Ex. Webhook #deploys, #alerts…'
                        : 'Ex. Bot Modération, Bot Support…'
                      : service === 'github'
                        ? 'Ex. GitHub PAT Crabe-Corp…'
                        : `Ex. ${displayName} Principal`
              }
              value={label}
              onChange={(e) => setLabel(e.target.value)}
              required
            />
          </div>

          {fields.map((field) => (
            <div className="form-group" key={field.key} style={{ marginBottom: 0 }}>
              <label className="form-label" htmlFor={`cred-field-${field.key}`}>
                {field.label}
                {editing && field.type === 'password' ? ' (laisser vide pour conserver)' : ''}
              </label>
              {field.type === 'select' ? (
                <select
                  id={`cred-field-${field.key}`}
                  className="form-input"
                  value={values[field.key] ?? field.options?.[0]?.value ?? ''}
                  onChange={(e) => setValues((prev) => ({ ...prev, [field.key]: e.target.value }))}
                >
                  {field.options?.map((opt) => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>
              ) : (
                <input
                  id={`cred-field-${field.key}`}
                  type={field.type === 'password' && showSecrets ? 'text' : field.type}
                  className="form-input"
                  placeholder={field.placeholder}
                  value={values[field.key] ?? ''}
                  onChange={(e) => setValues((prev) => ({ ...prev, [field.key]: e.target.value }))}
                />
              )}
              {field.hint && <p className="form-hint">{field.hint}</p>}
            </div>
          ))}

          <label style={{ display: 'inline-flex', alignItems: 'center', gap: 8, fontSize: 12, opacity: 0.85 }}>
            <input
              type="checkbox"
              checked={showSecrets}
              onChange={(e) => setShowSecrets(e.target.checked)}
            />
            Afficher les clés masquées
          </label>

          {error && (
            <p className="status-badge is-error" style={{ margin: 0, display: 'block' }}>
              {error}
            </p>
          )}

          <div style={{ display: 'flex', gap: 10, justifyContent: 'flex-end', marginTop: 6 }}>
            <button type="button" className="ghost-btn" onClick={onClose}>
              Annuler
            </button>
            <button type="submit" className="primary-btn" disabled={saving}>
              {saving ? 'Enregistrement…' : editing ? 'Mettre à jour' : 'Enregistrer'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
