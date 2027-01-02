import { useEffect, useMemo, useState } from 'react';
import { BrandLogo } from '../../components/ui/BrandLogo';
import { formatServiceLabel } from '../../data/seedData';
import { useI18n } from '../../i18n';
import { fetchAiModelsForCredential, type AIModelItem } from '../../lib/api/client';
import type { CredentialSummary } from '../../types/api';
import type { AiSubNodeData } from './FlowNodes';

interface AiSubNodeInspectorProps {
  nodeId: string;
  data: AiSubNodeData;
  credentials: CredentialSummary[];
  onChange: (patch: Partial<AiSubNodeData>) => void;
  onCreateCredential: (service: string) => void;
  onSwitchProvider: () => void;
}

export function AiSubNodeInspector({
  data,
  credentials,
  onChange,
  onCreateCredential,
  onSwitchProvider,
}: AiSubNodeInspectorProps) {
  const { locale } = useI18n();
  const [liveModels, setLiveModels] = useState<AIModelItem[]>([]);
  const [loadedCredId, setLoadedCredId] = useState('');
  const [modelSearch, setModelSearch] = useState('');
  const [defaultCfgText, setDefaultCfgText] = useState(() =>
    data.defaultConfig && Object.keys(data.defaultConfig).length > 0
      ? JSON.stringify(data.defaultConfig, null, 2)
      : '',
  );
  const [cfgJsonError, setCfgJsonError] = useState<string | null>(null);

  const aiCreds = useMemo(() => credentials.filter((c) => c.service === 'ai'), [credentials]);
  const matchingAiCreds = useMemo(() => {
    if (!data.provider) return aiCreds;
    const exact = aiCreds.filter((c) => c.metadata?.provider === data.provider);
    return exact.length > 0 ? exact : aiCreds;
  }, [aiCreds, data.provider]);

  const effectiveCredId = data.credentialId || matchingAiCreds[0]?.id || '';
  const loadingModels = data.slot === 'model' && Boolean(effectiveCredId) && loadedCredId !== effectiveCredId;

  useEffect(() => {
    if (data.slot !== 'model' || !effectiveCredId) return;
    let cancelled = false;
    fetchAiModelsForCredential(effectiveCredId)
      .then((res) => {
        if (cancelled) return;
        setLiveModels(res.models);
        setLoadedCredId(effectiveCredId);
      })
      .catch(() => {
        if (cancelled) return;
        setLiveModels([]);
        setLoadedCredId(effectiveCredId);
      });
    return () => {
      cancelled = true;
    };
  }, [data.slot, effectiveCredId]);

  const filteredModels = useMemo(() => {
    const q = modelSearch.trim().toLowerCase();
    if (!q) return liveModels;
    return liveModels.filter(
      (m) => m.id.toLowerCase().includes(q) || m.display_name.toLowerCase().includes(q),
    );
  }, [liveModels, modelSearch]);

  if (data.slot === 'model') {
    return (
      <div className="agent-inspector">
        <div className="agent-sub-header-card">
          <BrandLogo id={data.logoId} service="ai" size={22} />
          <div style={{ flex: 1, minWidth: 0 }}>
            <strong style={{ display: 'block', fontSize: 13 }}>{data.title}</strong>
            <small style={{ color: 'var(--color-secondary-text)', fontSize: 11 }}>
              {data.model || 'Modèle par défaut'}
            </small>
          </div>
          <button type="button" className="ghost-btn agent-add-tool-btn" onClick={onSwitchProvider}>
            Changer
          </button>
        </div>

        <div className="studio-field-section">
          <div className="agent-inspector-section-head">
            <label className="form-label" htmlFor="sub-model-cred" style={{ margin: 0 }}>
              Credential AI
            </label>
            <button type="button" className="token-chip" onClick={() => onCreateCredential('ai')}>
              + Nouveau
            </button>
          </div>
          <select
            id="sub-model-cred"
            className="form-input"
            value={data.credentialId ?? ''}
            onChange={(e) => onChange({ credentialId: e.target.value || null })}
          >
            <option value="">Par défaut (dernier credential AI)</option>
            {aiCreds.map((c) => (
              <option key={c.id} value={c.id}>
                {c.label}
                {c.metadata?.provider ? ` (${String(c.metadata.provider)})` : ''}
              </option>
            ))}
          </select>
        </div>

        <div className="studio-field-section">
          <label className="form-label" htmlFor="sub-model-name">
            Modèle actif
          </label>
          <input
            id="sub-model-name"
            type="text"
            className="form-input"
            value={data.model ?? ''}
            placeholder="ex: gemini-2.5-flash"
            onChange={(e) => onChange({ model: e.target.value, subtitle: e.target.value })}
          />
        </div>

        {loadingModels && (
          <p className="agent-empty-hint">Chargement des modèles en direct depuis ton API…</p>
        )}

        {liveModels.length > 0 && (
          <div className="studio-field-section">
            <span className="form-label">Modèles en direct ({liveModels.length})</span>
            <div className="cred-model-picker">
              <input
                type="search"
                className="form-input"
                placeholder="Rechercher un modèle (flash, pro, hydrogen…)"
                value={modelSearch}
                onChange={(e) => setModelSearch(e.target.value)}
              />
              <div className="cred-model-list" role="listbox" aria-label="Modèles en direct">
                {filteredModels.slice(0, 60).map((m) => {
                  const active = (data.model ?? '') === m.id;
                  return (
                    <button
                      key={m.id}
                      type="button"
                      role="option"
                      aria-selected={active}
                      className={`cred-model-option ${active ? 'is-active' : ''}`}
                      onClick={() => onChange({ model: m.id, subtitle: m.id })}
                    >
                      <strong>{m.display_name !== m.id ? m.display_name : m.id}</strong>
                      <small>{m.id}</small>
                    </button>
                  );
                })}
              </div>
            </div>
          </div>
        )}
      </div>
    );
  }

  if (data.slot === 'memory') {
    const backend = data.memoryBackend ?? 'redis';
    return (
      <div className="agent-inspector">
        <div className="studio-field-section">
          <span className="form-label">Type de mémoire</span>
          <div className="studio-option-list">
            <button
              type="button"
              className={`studio-option-card ${backend === 'redis' ? 'is-active' : ''}`}
              onClick={() =>
                onChange({
                  memoryBackend: 'redis',
                  title: 'Redis Chat Memory',
                  subtitle: `${data.sessionId || 'default'} · ${data.memoryWindow ?? 12} msgs`,
                })
              }
            >
              <span className="studio-option-name">Redis Chat Memory</span>
              <span className="studio-option-code">Persistant dans Redis</span>
            </button>
            <button
              type="button"
              className={`studio-option-card ${backend === 'simple' ? 'is-active' : ''}`}
              onClick={() =>
                onChange({
                  memoryBackend: 'simple',
                  title: 'Simple Memory',
                  subtitle: `${data.sessionId || 'default'} · ${data.memoryWindow ?? 12} msgs`,
                })
              }
            >
              <span className="studio-option-name">Simple Memory</span>
              <span className="studio-option-code">Buffer mémoire AREA</span>
            </button>
          </div>
        </div>

        <div className="studio-field-section">
          <label className="form-label" htmlFor="sub-mem-session">
            Session ID
          </label>
          <input
            id="sub-mem-session"
            type="text"
            className="form-input"
            value={data.sessionId ?? 'default'}
            onChange={(e) =>
              onChange({
                sessionId: e.target.value,
                subtitle: `${e.target.value || 'default'} · ${data.memoryWindow ?? 12} msgs`,
              })
            }
          />
        </div>

        <div className="studio-field-section">
          <label className="form-label" htmlFor="sub-mem-window">
            Context Window Length (messages)
          </label>
          <input
            id="sub-mem-window"
            type="number"
            min={2}
            max={40}
            className="form-input"
            value={data.memoryWindow ?? 12}
            onChange={(e) => {
              const win = Math.max(2, Math.min(40, Number(e.target.value) || 12));
              onChange({
                memoryWindow: win,
                subtitle: `${data.sessionId || 'default'} · ${win} msgs`,
              });
            }}
          />
        </div>
      </div>
    );
  }

  if (data.slot === 'output') {
    const keys = data.outputKeys ?? '';
    return (
      <div className="agent-inspector">
        <p className="agent-slot-callout">
          Force l&apos;AI Agent à retourner un objet JSON strict avec exactement ces clés.
        </p>
        <div className="studio-field-section">
          <label className="form-label" htmlFor="sub-output-keys">
            Clés JSON (séparées par virgules)
          </label>
          <input
            id="sub-output-keys"
            type="text"
            className="form-input"
            placeholder="summary, severity"
            value={keys}
            onChange={(e) => onChange({ outputKeys: e.target.value, subtitle: e.target.value || 'JSON' })}
          />
          <div className="token-row">
            {['summary, severity', 'category, reason', 'answer'].map((preset) => (
              <button
                key={preset}
                type="button"
                className="token-chip"
                onClick={() => onChange({ outputKeys: preset, subtitle: preset })}
              >
                {preset}
              </button>
            ))}
          </div>
        </div>
      </div>
    );
  }

  // Tool sub-node inspector
  const toolCreds = credentials.filter((c) => c.service === data.service);
  const needsAuth = data.service !== 'subworkflow';

  return (
    <div className="agent-inspector">
      <div className="agent-sub-header-card">
        <BrandLogo service={data.service} size={22} />
        <div style={{ flex: 1, minWidth: 0 }}>
          <strong style={{ display: 'block', fontSize: 13 }}>
            {formatServiceLabel(data.service, locale)}
          </strong>
          <small style={{ color: 'var(--color-secondary-text)', fontSize: 11 }}>
            {data.reaction}
          </small>
        </div>
      </div>

      {needsAuth && (
        <div className="studio-field-section">
          <div className="agent-inspector-section-head">
            <label className="form-label" htmlFor="sub-tool-cred" style={{ margin: 0 }}>
              Credential ({formatServiceLabel(data.service, locale)})
            </label>
            <button
              type="button"
              className="token-chip"
              onClick={() => onCreateCredential(data.service)}
            >
              + Nouveau
            </button>
          </div>
          <select
            id="sub-tool-cred"
            className="form-input"
            value={data.credentialId ?? ''}
            onChange={(e) => onChange({ credentialId: e.target.value || null })}
          >
            <option value="">Par défaut (dernier credential actif)</option>
            {toolCreds.map((c) => (
              <option key={c.id} value={c.id}>
                {c.label}
              </option>
            ))}
          </select>
          {toolCreds.length === 0 && (
            <p className="routine-trigger" style={{ marginTop: 6, fontSize: 11, color: '#f59e0b' }}>
              Aucun credential enregistré pour {formatServiceLabel(data.service, locale)} — clique sur « + Nouveau ».
            </p>
          )}
        </div>
      )}

      <div className="studio-field-section">
        <label className="form-label" htmlFor="sub-tool-name">
          Nom de l&apos;outil (vu par l&apos;IA)
        </label>
        <input
          id="sub-tool-name"
          type="text"
          className="form-input"
          value={data.toolName ?? `${data.service}_${data.reaction ?? ''}`}
          onChange={(e) => onChange({ toolName: e.target.value })}
        />
      </div>

      <div className="studio-field-section">
        <label className="form-label" htmlFor="sub-tool-desc">
          Description pour l&apos;AI Agent
        </label>
        <textarea
          id="sub-tool-desc"
          className="form-textarea"
          style={{ minHeight: 62 }}
          value={data.description ?? ''}
          placeholder="Explique à l'IA quand utiliser cet outil..."
          onChange={(e) => onChange({ description: e.target.value })}
        />
      </div>

      <div className="studio-field-section">
        <label className="form-label" htmlFor="sub-tool-cfg">
          Paramètres par défaut (JSON optionnel)
        </label>
        <textarea
          id="sub-tool-cfg"
          className="form-textarea"
          style={{ minHeight: 72, fontFamily: 'monospace', fontSize: 12 }}
          value={defaultCfgText}
          placeholder='{"owner": "Crabe-Corp", "repo": "AREA"}'
          onChange={(e) => {
            const raw = e.target.value;
            setDefaultCfgText(raw);
            if (!raw.trim()) {
              setCfgJsonError(null);
              onChange({ defaultConfig: {} });
              return;
            }
            try {
              const parsed = JSON.parse(raw);
              if (parsed && typeof parsed === 'object' && !Array.isArray(parsed)) {
                setCfgJsonError(null);
                onChange({ defaultConfig: parsed as Record<string, unknown> });
              } else {
                setCfgJsonError('Doit être un objet JSON { ... }.');
              }
            } catch {
              setCfgJsonError('JSON invalide.');
            }
          }}
        />
        {cfgJsonError && (
          <p className="routine-trigger" style={{ marginTop: 4, fontSize: 11, color: '#f87171' }}>
            {cfgJsonError}
          </p>
        )}
      </div>
    </div>
  );
}
