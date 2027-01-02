import { useEffect, useMemo, useState, type FormEvent, type KeyboardEvent as ReactKeyboardEvent } from 'react';
import { BrandLogo } from '../../components/ui/BrandLogo';
import { formatServiceLabel } from '../../data/seedData';
import { useI18n, type LocaleCode } from '../../i18n';
import {
  createCredential,
  fetchAiModelsForCredential,
  fetchAiModelsLive,
  updateCredential,
  type AIModelItem,
} from '../../lib/api/client';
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
  const known = new Set(['github', 'discord', 'jenkins', 'ai', 'database', 'google', 'notion']);
  return known.has(service) ? `${DOCS_BASE_URL}/${service}/` : `${DOCS_BASE_URL}/overview/`;
}

export interface CredentialType {
  id: string;
  name: string;
  service: string;
  fields: CredentialFieldSpec[];
  /** Constant values merged into the payload (e.g. the LLM provider). */
  fixed?: Record<string, string>;
  /** OAuth2 types are not filled in a form: they start the provider consent flow. */
  oauth?: boolean;
}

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

const aiFields = (keyPlaceholder: string, modelPlaceholder: string, withBaseUrl = false): CredentialFieldSpec[] => [
  { key: 'api_key', label: 'Clé API personnelle', type: 'password', placeholder: keyPlaceholder, required: true },
  { key: 'model', label: 'Modèle par défaut (optionnel)', type: 'text', placeholder: modelPlaceholder },
  ...(withBaseUrl
    ? [
        {
          key: 'base_url',
          label: 'URL de base API',
          type: 'url' as const,
          placeholder: 'https://api.groq.com/openai/v1',
          required: true,
          hint: 'Groq, Mistral, OpenRouter, Ollama… tout endpoint compatible OpenAI.',
        },
      ]
    : []),
];

export const API_CREDENTIAL_TYPES: CredentialType[] = [
  { id: 'discord_bot', name: 'Discord Bot API', service: 'discord', fields: DISCORD_BOT_FIELDS },
  { id: 'discord_webhook', name: 'Discord Webhook', service: 'discord', fields: DISCORD_WEBHOOK_FIELDS },
  {
    id: 'github_pat',
    name: 'GitHub PAT API',
    service: 'github',
    fields: [
      {
        key: 'access_token',
        label: 'Personal Access Token (PAT)',
        type: 'password',
        placeholder: 'ghp_… ou github_pat_…',
        required: true,
        hint: 'Scopes recommandés : repo, read:user.',
      },
    ],
  },
  {
    id: 'jenkins',
    name: 'Jenkins API',
    service: 'jenkins',
    fields: [
      { key: 'base_url', label: "URL de l'instance Jenkins", type: 'url', placeholder: 'https://jenkins.example.com', required: true },
      { key: 'username', label: "Nom d'utilisateur Jenkins", type: 'text', placeholder: 'admin', required: true },
      {
        key: 'api_token',
        label: 'API Token Jenkins',
        type: 'password',
        placeholder: 'Jenkins → Configure → API Token',
        required: true,
      },
    ],
  },
  {
    id: 'notion',
    name: 'Notion API',
    service: 'notion',
    fields: [
      {
        key: 'api_token',
        label: 'Internal Integration Secret',
        type: 'password',
        placeholder: 'ntn_… ou secret_…',
        required: true,
        hint: 'Crée une intégration sur notion.so/my-integrations puis partage la base/page avec elle.',
      },
    ],
  },
  { id: 'ai_gemini', name: 'Google Gemini API', service: 'ai', fixed: { provider: 'gemini' }, fields: aiFields('AIza…', 'gemini-2.5-flash') },
  { id: 'ai_anthropic', name: 'Anthropic API (Claude)', service: 'ai', fixed: { provider: 'anthropic' }, fields: aiFields('sk-ant-…', 'claude-sonnet-4-5-20250929') },
  { id: 'ai_openai', name: 'OpenAI API (ChatGPT)', service: 'ai', fixed: { provider: 'openai' }, fields: aiFields('sk-…', 'gpt-4o-mini') },
  { id: 'ai_compatible', name: 'OpenAI-compatible API', service: 'ai', fixed: { provider: 'openai_compatible' }, fields: aiFields('sk-…', 'llama-3.3-70b-versatile', true) },
  {
    id: 'database_postgres',
    name: 'PostgreSQL (externe read-only)',
    service: 'database',
    fields: [
      {
        key: 'connection_url',
        label: 'URL PostgreSQL externe (postgresql://...)',
        type: 'password',
        placeholder: 'postgresql://readonly:pass@db.supabase.co:5432/postgres',
        required: true,
        hint: 'Utilise un utilisateur SQL lecture seule. Les hôtes internes/localhost sont bloqués (anti-SSRF).',
      },
      {
        key: 'sslmode',
        label: 'SSL Mode (prefer / require / disable)',
        type: 'text',
        placeholder: 'require',
      },
    ],
  },
];

const GENERIC_FIELDS: CredentialFieldSpec[] = [
  { key: 'api_token', label: 'API Token / Key', type: 'password', placeholder: "Token d'accès", required: true },
  { key: 'base_url', label: "URL de l'instance (optionnel)", type: 'url', placeholder: 'https://…' },
];

function genericType(service: string, locale: LocaleCode): CredentialType {
  return { id: `generic_${service}`, name: `${formatServiceLabel(service, locale)} API`, service, fields: GENERIC_FIELDS };
}

export function detectType(cred: CredentialSummary, types: CredentialType[], locale: LocaleCode): CredentialType {
  const sameService = types.filter((t) => t.service === cred.service && !t.oauth);
  const found =
    cred.service === 'discord'
      ? sameService.find((t) => t.id === (cred.scopes.includes('bot_token') && !cred.scopes.includes('webhook_url') ? 'discord_bot' : 'discord_webhook'))
      : cred.service === 'ai'
        ? sameService.find((t) => t.fixed?.provider === cred.metadata?.provider)
        : sameService[0];
  return found ?? genericType(cred.service, locale);
}

interface CredentialModalProps {
  /** Restrict the picker to one service (e.g. when opened from a Workflow Studio node). */
  lockedService?: string;
  /** Existing credential to edit/rename/rotate. */
  editing?: CredentialSummary | null;
  /** Services offering an OAuth2 flow, listed in the picker as "<Service> OAuth2 API". */
  oauthServices?: string[];
  /** Called when an OAuth2 type is picked. Without it, OAuth2 types are hidden. */
  onOAuth?: (service: string) => void;
  onClose: () => void;
  onSaved: (credential: CredentialSummary) => void;
}

export function CredentialModal({
  lockedService,
  editing,
  oauthServices = [],
  onOAuth,
  onClose,
  onSaved,
}: CredentialModalProps) {
  const { locale } = useI18n();

  const types = useMemo(() => {
    const list = [...API_CREDENTIAL_TYPES];
    if (onOAuth) {
      for (const service of oauthServices) {
        list.push({
          id: `oauth_${service}`,
          name: `${formatServiceLabel(service, locale)} OAuth2 API`,
          service,
          fields: [],
          oauth: true,
        });
      }
    }
    return lockedService ? list.filter((t) => t.service === lockedService) : list;
  }, [lockedService, oauthServices, onOAuth, locale]);

  const [selected, setSelected] = useState<CredentialType | null>(() => {
    if (editing) return detectType(editing, API_CREDENTIAL_TYPES, locale);
    if (lockedService) {
      const apiTypes = types.filter((t) => !t.oauth);
      if (apiTypes.length === 1 || types.length === 0) return apiTypes[0] ?? genericType(lockedService, locale);
    }
    return null;
  });
  const [query, setQuery] = useState('');
  const [highlight, setHighlight] = useState(0);
  const [label, setLabel] = useState(editing?.label ?? '');
  const [values, setValues] = useState<Record<string, string>>({ ...(editing?.metadata ?? {}) });
  const [showSecrets, setShowSecrets] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [liveModels, setLiveModels] = useState<AIModelItem[]>([]);
  const [modelFilter, setModelFilter] = useState('');
  const [loadingModels, setLoadingModels] = useState(false);
  const [modelsNote, setModelsNote] = useState<string | null>(null);

  const filteredLiveModels = useMemo(() => {
    const q = modelFilter.trim().toLowerCase();
    if (!q) return liveModels;
    return liveModels.filter(
      (m) => m.id.toLowerCase().includes(q) || m.display_name.toLowerCase().includes(q),
    );
  }, [liveModels, modelFilter]);

  async function handleLoadModels() {
    if (!selected || selected.service !== 'ai') return;
    const provider = selected.fixed?.provider ?? 'openai';
    const apiKey = (values.api_key ?? '').trim();
    const baseUrl = (values.base_url ?? '').trim() || undefined;
    setLoadingModels(true);
    setModelsNote(null);
    setError(null);
    try {
      const res = apiKey
        ? await fetchAiModelsLive({ provider, api_key: apiKey, base_url: baseUrl })
        : editing
          ? await fetchAiModelsForCredential(editing.id)
          : null;
      if (!res) {
        setModelsNote('Renseigne d’abord ta clé API pour charger les modèles.');
        return;
      }
      setLiveModels(res.models);
      setModelsNote(
        res.models.length > 0
          ? `${res.models.length} modèle(s) chargé(s) en direct depuis ${res.provider}.`
          : 'Aucun modèle retourné par le fournisseur.',
      );
      if (res.models.length > 0 && !(values.model ?? '').trim()) {
        setValues((prev) => ({ ...prev, model: res.models[0].id }));
      }
    } catch (err) {
      setError(
        err instanceof Error ? err.message : 'Impossible de récupérer les modèles en direct.',
      );
    } finally {
      setLoadingModels(false);
    }
  }

  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if (e.key === 'Escape') onClose();
    }
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [onClose]);

  const matches = useMemo(() => {
    const q = query.trim().toLowerCase();
    return q ? types.filter((t) => t.name.toLowerCase().includes(q)) : types;
  }, [types, query]);

  function pick(type: CredentialType) {
    if (type.oauth) {
      onOAuth?.(type.service);
      onClose();
      return;
    }
    setSelected(type);
    setValues({});
    setLiveModels([]);
    setModelsNote(null);
    setError(null);
  }

  function onPickerKey(e: ReactKeyboardEvent<HTMLInputElement>) {
    if (e.key === 'ArrowDown') {
      e.preventDefault();
      setHighlight((h) => Math.min(h + 1, matches.length - 1));
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      setHighlight((h) => Math.max(h - 1, 0));
    } else if (e.key === 'Enter' && matches[highlight]) {
      e.preventDefault();
      pick(matches[highlight]);
    }
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (!selected) return;
    setError(null);

    const trimmedLabel = label.trim() || selected.name;
    const cleaned: Record<string, string> = {};
    for (const field of selected.fields) {
      const val = (values[field.key] ?? '').trim();
      if (val) cleaned[field.key] = val;
    }

    if (!editing) {
      for (const field of selected.fields) {
        if (field.required && !cleaned[field.key]) {
          setError(`Le champ « ${field.label} » est obligatoire.`);
          return;
        }
      }
    }
    const hasInput = Object.keys(cleaned).length > 0;
    const credentials = hasInput || !editing ? { ...cleaned, ...selected.fixed } : {};

    setSaving(true);
    try {
      const saved = editing
        ? await updateCredential(editing.id, {
            label: trimmedLabel,
            ...(hasInput ? { credentials } : {}),
          })
        : await createCredential({ service: selected.service, label: trimmedLabel, credentials });
      onSaved(saved);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Échec de l'enregistrement du credential.");
    } finally {
      setSaving(false);
    }
  }

  const title = editing
    ? `Modifier « ${editing.label} »`
    : selected
      ? `Nouveau credential · ${selected.name}`
      : 'Ajouter un credential';

  return (
    <div
      className="cred-overlay"
      role="dialog"
      aria-modal="true"
      aria-label={title}
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div className="panel-card cred-dialog">
        <div className="cred-dialog-head">
          <h3 className="cred-dialog-title">
            {selected && <span className="cred-type-icon"><BrandLogo id={selected.id} service={selected.service} size={28} /></span>}
            {title}
          </h3>
          <button type="button" className="ghost-btn" aria-label="Fermer" onClick={onClose}>
            ✕
          </button>
        </div>

        {!selected ? (
          <div>
            <p className="routine-trigger" style={{ margin: '0 0 12px' }}>
              Sélectionne une application ou un service à connecter
            </p>
            <input
              autoFocus
              type="search"
              className="form-input"
              role="combobox"
              aria-expanded="true"
              aria-controls="cred-type-list"
              placeholder="Rechercher une application…"
              value={query}
              onChange={(e) => {
                setQuery(e.target.value);
                setHighlight(0);
              }}
              onKeyDown={onPickerKey}
            />
            <ul id="cred-type-list" role="listbox" className="cred-type-list">
              {matches.map((type, idx) => (
                <li key={type.id} role="option" aria-selected={idx === highlight}>
                  <button
                    type="button"
                    className={`cred-type-item ${idx === highlight ? 'is-active' : ''}`}
                    onMouseEnter={() => setHighlight(idx)}
                    onClick={() => pick(type)}
                  >
                    <span className="cred-type-icon">
                      <BrandLogo id={type.id} service={type.service} size={28} />
                    </span>
                    {type.name}
                  </button>
                </li>
              ))}
              {matches.length === 0 && <li className="cred-type-empty">Aucun service ne correspond.</li>}
            </ul>
          </div>
        ) : (
          <form onSubmit={handleSubmit} style={{ display: 'grid', gap: 14 }}>
            <div className="cred-docs-row">
              <span>Besoin d’aide pour récupérer cette clé ?</span>
              <a href={getCredentialDocsUrl(selected.service)} target="_blank" rel="noopener noreferrer">
                Guide ↗
              </a>
            </div>

            <div className="form-group" style={{ marginBottom: 0 }}>
              <label className="form-label" htmlFor="cred-modal-label">
                Nom du credential
              </label>
              <input
                id="cred-modal-label"
                type="text"
                className="form-input"
                placeholder={`Ex. ${selected.name} principal`}
                value={label}
                onChange={(e) => setLabel(e.target.value)}
                required
              />
            </div>

            {selected.fields.map((field) => {
              const isAiModelField = selected.service === 'ai' && field.key === 'model';
              return (
                <div className="form-group" key={field.key} style={{ marginBottom: 0 }}>
                  <div
                    style={{
                      display: 'flex',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      gap: 8,
                    }}
                  >
                    <label className="form-label" htmlFor={`cred-field-${field.key}`}>
                      {field.label}
                      {editing && field.type === 'password' ? ' (laisser vide pour conserver)' : ''}
                    </label>
                    {isAiModelField && (
                      <button
                        type="button"
                        className="ghost-btn"
                        style={{ padding: '3px 9px', fontSize: 11 }}
                        disabled={loadingModels}
                        onClick={() => void handleLoadModels()}
                      >
                        {loadingModels ? 'Chargement…' : '↻ Charger les modèles'}
                      </button>
                    )}
                  </div>
                  {isAiModelField && liveModels.length > 0 ? (
                    <div className="cred-model-picker">
                      <input
                        id={`cred-field-${field.key}`}
                        type="search"
                        className="form-input"
                        placeholder="Rechercher un modèle (ex: flash, hydrogen, pro)…"
                        value={modelFilter}
                        onChange={(e) => setModelFilter(e.target.value)}
                      />
                      <div className="cred-model-list" role="listbox" aria-label="Modèles disponibles">
                        {filteredLiveModels.slice(0, 60).map((m) => {
                          const isActive = (values[field.key] ?? '') === m.id;
                          return (
                            <button
                              key={m.id}
                              type="button"
                              role="option"
                              aria-selected={isActive}
                              className={`cred-model-option ${isActive ? 'is-active' : ''}`}
                              onClick={() => setValues((prev) => ({ ...prev, [field.key]: m.id }))}
                            >
                              <strong>{m.display_name !== m.id ? m.display_name : m.id}</strong>
                              <small>{m.id}</small>
                            </button>
                          );
                        })}
                        {filteredLiveModels.length === 0 && (
                          <p className="agent-empty-hint" style={{ padding: 8 }}>
                            Aucun modèle trouvé.
                          </p>
                        )}
                      </div>
                    </div>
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
                  {isAiModelField && modelsNote && <p className="form-hint">{modelsNote}</p>}
                  {field.hint && <p className="form-hint">{field.hint}</p>}
                </div>
              );
            })}

            <label style={{ display: 'inline-flex', alignItems: 'center', gap: 8, fontSize: 12, opacity: 0.85 }}>
              <input type="checkbox" checked={showSecrets} onChange={(e) => setShowSecrets(e.target.checked)} />
              Afficher les clés masquées
            </label>

            {error && (
              <p className="status-badge is-error" style={{ margin: 0, display: 'block' }}>
                {error}
              </p>
            )}

            <div style={{ display: 'flex', gap: 10, justifyContent: 'space-between', marginTop: 6 }}>
              {!editing && types.length !== 1 ? (
                <button type="button" className="ghost-btn" onClick={() => setSelected(null)}>
                  ← Changer de service
                </button>
              ) : (
                <span />
              )}
              <div style={{ display: 'flex', gap: 10 }}>
                <button type="button" className="ghost-btn" onClick={onClose}>
                  Annuler
                </button>
                <button type="submit" className="primary-btn" disabled={saving}>
                  {saving ? 'Enregistrement…' : editing ? 'Mettre à jour' : 'Enregistrer'}
                </button>
              </div>
            </div>
          </form>
        )}
      </div>
    </div>
  );
}
