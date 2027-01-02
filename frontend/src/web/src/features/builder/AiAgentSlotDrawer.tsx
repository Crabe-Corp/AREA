import { useEffect, useMemo, useState } from 'react';
import { BrandLogo } from '../../components/ui/BrandLogo';
import { formatServiceLabel } from '../../data/seedData';
import { useI18n } from '../../i18n';
import { fetchAiModelsForCredential, type AIModelItem } from '../../lib/api/client';
import type { CredentialSummary, ServiceItem } from '../../types/api';

export type AgentSlotKind = 'model' | 'memory' | 'tools' | 'output';

export interface ProviderPreset {
  id: string;
  label: string;
  subtitle: string;
  provider: string;
  defaultModel: string;
  logoId: string;
}

export const PROVIDER_CATALOG: ProviderPreset[] = [
  {
    id: 'gemini',
    label: 'Google Gemini Chat Model',
    subtitle: 'Chat Model Google Gemini',
    provider: 'gemini',
    defaultModel: 'gemini-2.5-flash',
    logoId: 'ai_gemini',
  },
  {
    id: 'anthropic',
    label: 'Anthropic Chat Model',
    subtitle: 'Language Model Anthropic (Claude)',
    provider: 'anthropic',
    defaultModel: 'claude-sonnet-4-5-20250929',
    logoId: 'ai_anthropic',
  },
  {
    id: 'openai',
    label: 'OpenAI Chat Model',
    subtitle: 'Language Model OpenAI (ChatGPT)',
    provider: 'openai',
    defaultModel: 'gpt-4o-mini',
    logoId: 'ai_openai',
  },
  {
    id: 'groq',
    label: 'Groq Chat Model',
    subtitle: 'OpenAI-compatible · Ultra fast inference',
    provider: 'openai_compatible',
    defaultModel: 'llama-3.3-70b-versatile',
    logoId: 'ai',
  },
  {
    id: 'mistral',
    label: 'Mistral Cloud Chat Model',
    subtitle: 'OpenAI-compatible · Mistral AI',
    provider: 'openai_compatible',
    defaultModel: 'mistral-small-latest',
    logoId: 'ai',
  },
  {
    id: 'deterministic',
    label: 'Deterministic Test Model',
    subtitle: '100% offline · No API key required',
    provider: 'deterministic',
    defaultModel: 'deterministic-v1',
    logoId: 'ai',
  },
];

interface AiAgentSlotDrawerProps {
  slot: AgentSlotKind;
  width?: number;
  catalog: ServiceItem[];
  credentials: CredentialSummary[];
  onAttachModel: (payload: {
    title: string;
    provider: string;
    model: string;
    logoId: string;
    credentialId: string | null;
  }) => void;
  onAttachMemory: (payload: { backend: 'simple' | 'redis'; title: string }) => void;
  onAttachTool: (payload: {
    service: string;
    reaction: string;
    title: string;
    description: string;
    credentialId: string | null;
  }) => void;
  onAttachOutput: (keys: string) => void;
  onClose: () => void;
}

const TOOL_FORBIDDEN_SERVICES = new Set(['ai', 'schedule', 'manual', 'webhook']);

export function AiAgentSlotDrawer({
  slot,
  width,
  catalog,
  credentials,
  onAttachModel,
  onAttachMemory,
  onAttachTool,
  onAttachOutput,
  onClose,
}: AiAgentSlotDrawerProps) {
  const { locale } = useI18n();
  const [search, setSearch] = useState('');
  const [activeProvider, setActiveProvider] = useState<ProviderPreset | null>(null);
  const [modelSearch, setModelSearch] = useState('');
  const [outputKeysInput, setOutputKeysInput] = useState('summary, severity');
  const [showApps, setShowApps] = useState(true);
  const [liveByProvider, setLiveByProvider] = useState<
    Record<string, { models: AIModelItem[]; credId: string }>
  >({});
  const [loadedKey, setLoadedKey] = useState('');

  const aiCreds = useMemo(() => credentials.filter((c) => c.service === 'ai'), [credentials]);
  const aiCredsKey = useMemo(() => aiCreds.map((c) => c.id).join(','), [aiCreds]);
  const loadingLiveModels = slot === 'model' && aiCreds.length > 0 && loadedKey !== aiCredsKey;

  useEffect(() => {
    if (slot !== 'model' || aiCreds.length === 0) return;
    let cancelled = false;
    Promise.allSettled(
      aiCreds.map(async (cred) => {
        const res = await fetchAiModelsForCredential(cred.id);
        return { provider: res.provider, models: res.models, credId: cred.id };
      }),
    ).then((results) => {
      if (cancelled) return;
      const grouped: Record<string, { models: AIModelItem[]; credId: string }> = {};
      for (const r of results) {
        if (r.status === 'fulfilled') {
          grouped[r.value.provider] = { models: r.value.models, credId: r.value.credId };
        }
      }
      setLiveByProvider(grouped);
      setLoadedKey(aiCredsKey);
    });
    return () => {
      cancelled = true;
    };
  }, [slot, aiCreds, aiCredsKey]);

  const normalizedQuery = search.trim().toLowerCase();

  const filteredProviders = useMemo(() => {
    if (!normalizedQuery) return PROVIDER_CATALOG;
    return PROVIDER_CATALOG.filter(
      (p) =>
        p.label.toLowerCase().includes(normalizedQuery) ||
        p.subtitle.toLowerCase().includes(normalizedQuery) ||
        p.provider.toLowerCase().includes(normalizedQuery),
    );
  }, [normalizedQuery]);

  const activeProviderModels = useMemo(() => {
    if (!activeProvider) return [];
    const live = liveByProvider[activeProvider.provider]?.models ?? [];
    const baseList: AIModelItem[] =
      live.length > 0
        ? live
        : [{ id: activeProvider.defaultModel, display_name: activeProvider.defaultModel }];
    const q = modelSearch.trim().toLowerCase();
    if (!q) return baseList;
    return baseList.filter(
      (m) => m.id.toLowerCase().includes(q) || m.display_name.toLowerCase().includes(q),
    );
  }, [activeProvider, liveByProvider, modelSearch]);

  const toolItems = useMemo(() => {
    const recommended: { service: string; reaction: string; title: string; description: string }[] = [
      {
        service: 'database',
        reaction: 'query_readonly',
        title: 'PostgreSQL Tool (read-only)',
        description:
          locale === 'en'
            ? 'Run safe SELECT/WITH SQL queries on your external PostgreSQL DB (SSRF-protected).'
            : 'Exécute des requêtes SQL SELECT/WITH sur ta base PostgreSQL externe (anti-SSRF).',
      },
      {
        service: 'subworkflow',
        reaction: 'execute_workflow',
        title: 'Call AREA Workflow Tool',
        description:
          locale === 'en'
            ? 'Uses another workflow in your account as a reusable tool.'
            : 'Appelle un autre workflow de ton compte comme outil réutilisable.',
      },
    ];

    const appActions: { service: string; reaction: string; title: string; description: string }[] = [];
    for (const srv of catalog) {
      if (TOOL_FORBIDDEN_SERVICES.has(srv.name) || srv.name === 'database' || srv.name === 'subworkflow') {
        continue;
      }
      for (const react of srv.reactions) {
        appActions.push({
          service: srv.name,
          reaction: react.name,
          title: `${formatServiceLabel(srv.name, locale)} — ${react.name}`,
          description: react.description,
        });
      }
    }

    const matches = (item: { service: string; reaction: string; title: string; description: string }) => {
      if (!normalizedQuery) return true;
      return (
        item.title.toLowerCase().includes(normalizedQuery) ||
        item.service.toLowerCase().includes(normalizedQuery) ||
        item.reaction.toLowerCase().includes(normalizedQuery) ||
        item.description.toLowerCase().includes(normalizedQuery)
      );
    };

    return {
      recommended: recommended.filter(matches),
      apps: appActions.filter(matches),
    };
  }, [catalog, locale, normalizedQuery]);

  const headerTitle =
    slot === 'model'
      ? activeProvider
        ? activeProvider.label
        : 'Language Models'
      : slot === 'memory'
        ? 'Memory'
        : slot === 'output'
          ? 'Output Parser'
          : 'Tools';

  return (
    <aside
      className="agent-slot-drawer"
      style={width ? { width } : undefined}
      aria-label={headerTitle}
    >
      <div className="agent-slot-drawer-head">
        <div className="agent-slot-drawer-title">
          {slot === 'model' && activeProvider && (
            <button
              type="button"
              className="agent-drawer-back"
              aria-label="Retour aux fournisseurs"
              onClick={() => {
                setActiveProvider(null);
                setModelSearch('');
              }}
            >
              ←
            </button>
          )}
          <h3>{headerTitle}</h3>
        </div>
        <button type="button" className="agent-tool-remove" aria-label="Fermer" onClick={onClose}>
          ×
        </button>
      </div>

      {slot === 'model' && !activeProvider && (
        <div className="agent-slot-search-wrap">
          <input
            type="search"
            className="form-input agent-slot-search"
            placeholder="Search nodes..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            autoFocus
          />
        </div>
      )}

      {slot === 'model' && activeProvider && (
        <div className="agent-slot-search-wrap">
          <input
            type="search"
            className="form-input agent-slot-search"
            placeholder={`Rechercher un modèle ${activeProvider.provider}...`}
            value={modelSearch}
            onChange={(e) => setModelSearch(e.target.value)}
            autoFocus
          />
        </div>
      )}

      {slot === 'tools' && (
        <div className="agent-slot-search-wrap">
          <input
            type="search"
            className="form-input agent-slot-search"
            placeholder="Search tools..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            autoFocus
          />
        </div>
      )}

      <div className="agent-slot-drawer-body">
        {slot === 'model' && !activeProvider && (
          <div className="agent-slot-list">
            {filteredProviders.map((prov) => {
              const count = liveByProvider[prov.provider]?.models.length ?? 0;
              return (
                <button
                  key={prov.id}
                  type="button"
                  className="agent-n8n-row"
                  onClick={() => {
                    setActiveProvider(prov);
                    setModelSearch('');
                  }}
                >
                  <span className="agent-n8n-avatar">
                    <BrandLogo id={prov.logoId} service="ai" size={20} />
                  </span>
                  <span className="agent-slot-item-text">
                    <strong>{prov.label}</strong>
                    <small>
                      {count > 0 ? `${prov.subtitle} · ${count} modèles en direct` : prov.subtitle}
                    </small>
                  </span>
                  <span className="agent-n8n-chevron">›</span>
                </button>
              );
            })}
          </div>
        )}

        {slot === 'model' && activeProvider && (
          <div className="agent-slot-list">
            {loadingLiveModels && (
              <p className="agent-empty-hint">Chargement des modèles en direct…</p>
            )}
            {activeProviderModels.length === 0 ? (
              <p className="agent-empty-hint">Aucun modèle ne correspond à « {modelSearch} ».</p>
            ) : (
              activeProviderModels.map((m) => {
                const liveInfo = liveByProvider[activeProvider.provider];
                const matchingCred =
                  liveInfo?.credId ??
                  aiCreds.find((c) => c.metadata?.provider === activeProvider.provider)?.id ??
                  null;
                return (
                  <button
                    key={m.id}
                    type="button"
                    className="agent-n8n-row"
                    onClick={() => {
                      onAttachModel({
                        title: activeProvider.label,
                        provider: activeProvider.provider,
                        model: m.id,
                        logoId: activeProvider.logoId,
                        credentialId: matchingCred,
                      });
                      onClose();
                    }}
                  >
                    <span className="agent-n8n-avatar">
                      <BrandLogo id={activeProvider.logoId} service="ai" size={18} />
                    </span>
                    <span className="agent-slot-item-text">
                      <strong>{m.display_name !== m.id ? m.display_name : m.id}</strong>
                      <small>{m.id}</small>
                    </span>
                  </button>
                );
              })
            )}
          </div>
        )}

        {slot === 'memory' && (
          <div className="agent-slot-list">
            <p className="agent-slot-callout">
              Memory allows an AI model to remember and reference past interactions with it.
            </p>
            <span className="agent-slot-group-label">For beginners</span>
            <button
              type="button"
              className="agent-n8n-row"
              onClick={() => {
                onAttachMemory({ backend: 'simple', title: 'Simple Memory' });
                onClose();
              }}
            >
              <span className="agent-n8n-avatar">⚡</span>
              <span className="agent-slot-item-text">
                <strong>Simple Memory</strong>
                <small>Stores in AREA memory, so no credentials required</small>
              </span>
            </button>

            <span className="agent-slot-group-label" style={{ marginTop: 8 }}>
              Other memories
            </span>
            <button
              type="button"
              className="agent-n8n-row"
              onClick={() => {
                onAttachMemory({ backend: 'redis', title: 'Redis Chat Memory' });
                onClose();
              }}
            >
              <span className="agent-n8n-avatar">🔴</span>
              <span className="agent-slot-item-text">
                <strong>Redis Chat Memory</strong>
                <small>Stores the chat history in Redis across workflow runs</small>
              </span>
            </button>
          </div>
        )}

        {slot === 'tools' && (
          <div className="agent-slot-list">
            {toolItems.recommended.length > 0 && (
              <>
                <span className="agent-slot-group-label">Recommended Tools</span>
                {toolItems.recommended.map((item) => {
                  const firstCred = credentials.find((c) => c.service === item.service)?.id ?? null;
                  return (
                    <button
                      key={`${item.service}-${item.reaction}`}
                      type="button"
                      className="agent-n8n-row"
                      onClick={() => {
                        onAttachTool({
                          service: item.service,
                          reaction: item.reaction,
                          title: item.title,
                          description: item.description,
                          credentialId: firstCred,
                        });
                        onClose();
                      }}
                    >
                      <span className="agent-n8n-avatar">
                        <BrandLogo service={item.service} size={18} />
                      </span>
                      <span className="agent-slot-item-text">
                        <strong>{item.title}</strong>
                        <small>{item.description}</small>
                      </span>
                    </button>
                  );
                })}
              </>
            )}

            <button
              type="button"
              className="agent-slot-group-toggle"
              onClick={() => setShowApps((v) => !v)}
            >
              <span>Action in an app ({toolItems.apps.length})</span>
              <span>{showApps ? '▾' : '▸'}</span>
            </button>

            {showApps &&
              toolItems.apps.map((item) => {
                const firstCred = credentials.find((c) => c.service === item.service)?.id ?? null;
                return (
                  <button
                    key={`${item.service}-${item.reaction}`}
                    type="button"
                    className="agent-n8n-row"
                    onClick={() => {
                      onAttachTool({
                        service: item.service,
                        reaction: item.reaction,
                        title: item.title,
                        description: item.description,
                        credentialId: firstCred,
                      });
                      onClose();
                    }}
                  >
                    <span className="agent-n8n-avatar">
                      <BrandLogo service={item.service} size={18} />
                    </span>
                    <span className="agent-slot-item-text">
                      <strong>{item.title}</strong>
                      <small>{item.description}</small>
                    </span>
                  </button>
                );
              })}
          </div>
        )}

        {slot === 'output' && (
          <div className="agent-slot-subform">
            <p className="agent-slot-callout">
              Structured Output Parser — force l&apos;AI Agent à retourner un JSON strict.
            </p>
            <label className="form-label" htmlFor="drawer-output-keys">
              Clés JSON (séparées par virgules)
            </label>
            <input
              id="drawer-output-keys"
              type="text"
              className="form-input"
              placeholder="summary, severity"
              value={outputKeysInput}
              onChange={(e) => setOutputKeysInput(e.target.value)}
            />
            <div className="token-row" style={{ marginTop: 8 }}>
              {['summary, severity', 'category, reason', 'answer'].map((preset) => (
                <button
                  key={preset}
                  type="button"
                  className="token-chip"
                  onClick={() => setOutputKeysInput(preset)}
                >
                  {preset}
                </button>
              ))}
            </div>
            <button
              type="button"
              className="primary-btn"
              style={{ marginTop: 12 }}
              onClick={() => {
                onAttachOutput(outputKeysInput);
                onClose();
              }}
            >
              Attacher Output Parser
            </button>
          </div>
        )}
      </div>
    </aside>
  );
}
