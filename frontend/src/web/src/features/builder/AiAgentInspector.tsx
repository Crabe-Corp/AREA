import type { AgentConnectedSummary } from './FlowNodes';
import type { AgentSlotKind } from './AiAgentSlotDrawer';

export interface AiAgentToolConfig {
  name?: string;
  service: string;
  reaction: string;
  description?: string;
  credential_id?: string | null;
  default_config?: Record<string, unknown>;
}

export interface AiAgentConfigState {
  prompt: string;
  system_prompt: string;
  model: string;
  output_keys: string;
  max_iterations: number;
  memory_enabled: boolean;
  memory_backend?: 'simple' | 'redis';
  memory_session_id: string;
  memory_window: number;
  dry_run: boolean;
  tools: AiAgentToolConfig[];
}

export const DEFAULT_AGENT_CONFIG: AiAgentConfigState = {
  prompt: '{{ trigger.title }}',
  system_prompt: '',
  model: '',
  output_keys: '',
  max_iterations: 5,
  memory_enabled: false,
  memory_backend: 'redis',
  memory_session_id: 'default',
  memory_window: 12,
  dry_run: false,
  tools: [],
};

export function parseAgentConfig(raw?: Record<string, unknown>): AiAgentConfigState {
  if (!raw) return { ...DEFAULT_AGENT_CONFIG, tools: [] };
  const rawKeys = raw.output_keys;
  const outputKeys = Array.isArray(rawKeys)
    ? rawKeys.map((k) => String(k)).join(', ')
    : typeof rawKeys === 'string'
      ? rawKeys
      : '';
  const rawTools = Array.isArray(raw.tools) ? raw.tools : [];
  const tools: AiAgentToolConfig[] = rawTools
    .filter((item): item is Record<string, unknown> => Boolean(item) && typeof item === 'object')
    .map((item) => ({
      name: typeof item.name === 'string' ? item.name : undefined,
      service: String(item.service ?? ''),
      reaction: String(item.reaction ?? ''),
      description: typeof item.description === 'string' ? item.description : undefined,
      credential_id: typeof item.credential_id === 'string' ? item.credential_id : null,
      default_config:
        item.default_config && typeof item.default_config === 'object'
          ? (item.default_config as Record<string, unknown>)
          : undefined,
    }))
    .filter((t) => t.service && t.reaction);

  return {
    prompt: typeof raw.prompt === 'string' ? raw.prompt : DEFAULT_AGENT_CONFIG.prompt,
    system_prompt: typeof raw.system_prompt === 'string' ? raw.system_prompt : '',
    model: typeof raw.model === 'string' ? raw.model : '',
    output_keys: outputKeys,
    max_iterations: typeof raw.max_iterations === 'number' ? raw.max_iterations : 5,
    memory_enabled: Boolean(raw.memory_enabled),
    memory_backend: raw.memory_backend === 'simple' ? 'simple' : 'redis',
    memory_session_id:
      typeof raw.memory_session_id === 'string' && raw.memory_session_id.trim()
        ? raw.memory_session_id
        : 'default',
    memory_window: typeof raw.memory_window === 'number' ? raw.memory_window : 12,
    dry_run: Boolean(raw.dry_run),
    tools,
  };
}

export function serializeAgentConfig(state: AiAgentConfigState): Record<string, unknown> {
  const outputKeys = state.output_keys
    .split(',')
    .map((k) => k.trim())
    .filter(Boolean);
  return {
    prompt: state.prompt,
    system_prompt: state.system_prompt,
    ...(state.model.trim() ? { model: state.model.trim() } : {}),
    ...(outputKeys.length > 0 ? { output_keys: outputKeys } : {}),
    max_iterations: Math.max(1, Math.min(5, state.max_iterations || 5)),
    memory_enabled: state.memory_enabled,
    memory_backend: state.memory_backend ?? 'redis',
    memory_session_id: state.memory_session_id.trim() || 'default',
    memory_window: Math.max(2, Math.min(40, state.memory_window || 12)),
    dry_run: state.dry_run,
    tools: state.tools.map((t) => ({
      name: t.name?.trim() || `${t.service}_${t.reaction}`,
      service: t.service,
      reaction: t.reaction,
      ...(t.description?.trim() ? { description: t.description.trim() } : {}),
      ...(t.credential_id ? { credential_id: t.credential_id } : {}),
      ...(t.default_config && Object.keys(t.default_config).length > 0
        ? { default_config: t.default_config }
        : {}),
    })),
  };
}

interface AiAgentInspectorProps {
  config: AiAgentConfigState;
  connected: AgentConnectedSummary;
  availableFields: string[];
  onChange: (next: AiAgentConfigState) => void;
  onOpenSlot: (slot: AgentSlotKind) => void;
}

export function AiAgentInspector({
  config,
  connected,
  availableFields,
  onChange,
  onOpenSlot,
}: AiAgentInspectorProps) {
  return (
    <div className="agent-inspector">
      <div className="studio-field-section">
        <label className="form-label" htmlFor="agent-prompt">
          Prompt (User Message)
        </label>
        <textarea
          id="agent-prompt"
          className="form-textarea"
          value={config.prompt}
          placeholder="Analyse {{ trigger.title }} et utilise les outils si besoin..."
          onChange={(e) => onChange({ ...config, prompt: e.target.value })}
        />
        <div className="token-row">
          {availableFields.map((field) => (
            <button
              key={field}
              type="button"
              className="token-chip"
              onClick={() =>
                onChange({
                  ...config,
                  prompt: `${config.prompt} {{ trigger.${field} }}`.trim(),
                })
              }
            >
              {`+ {{ ${field} }}`}
            </button>
          ))}
        </div>
      </div>

      <div className="studio-field-section">
        <label className="form-label" htmlFor="agent-system-prompt">
          System Message (optionnel)
        </label>
        <textarea
          id="agent-system-prompt"
          className="form-textarea"
          style={{ minHeight: 68 }}
          value={config.system_prompt}
          placeholder="Tu es un assistant SRE. Utilise les outils uniquement si nécessaire."
          onChange={(e) => onChange({ ...config, system_prompt: e.target.value })}
        />
      </div>

      <div className="agent-inspector-grid">
        <div className="studio-field-section">
          <label className="form-label" htmlFor="agent-max-iter">
            Max Iterations
          </label>
          <input
            id="agent-max-iter"
            type="number"
            min={1}
            max={5}
            className="form-input"
            value={config.max_iterations}
            onChange={(e) =>
              onChange({
                ...config,
                max_iterations: Math.max(1, Math.min(5, Number(e.target.value) || 1)),
              })
            }
          />
        </div>
        <div className="studio-field-section" style={{ display: 'flex', alignItems: 'flex-end' }}>
          <label className="agent-toggle-row" htmlFor="agent-dry-run-toggle" style={{ paddingBottom: 8 }}>
            <input
              id="agent-dry-run-toggle"
              type="checkbox"
              checked={config.dry_run}
              onChange={(e) => onChange({ ...config, dry_run: e.target.checked })}
            />
            <span>Dry-run</span>
          </label>
        </div>
      </div>

      <p className="agent-empty-hint">
        Clique sur un nœud rond sous l&apos;AI Agent pour configurer son modèle, sa mémoire ou ses outils.
      </p>

      <div className="agent-bottom-slots" role="group" aria-label="AI Agent connections">
        <button type="button" className="agent-bottom-slot-btn" onClick={() => onOpenSlot('model')}>
          <span className="agent-bottom-slot-label">Chat Model*</span>
          <span className={`agent-bottom-slot-plus ${connected.hasModel ? 'is-active' : ''}`}>
            {connected.hasModel ? '✓' : '+'}
          </span>
        </button>
        <button type="button" className="agent-bottom-slot-btn" onClick={() => onOpenSlot('memory')}>
          <span className="agent-bottom-slot-label">Memory</span>
          <span className={`agent-bottom-slot-plus ${connected.hasMemory ? 'is-active' : ''}`}>
            {connected.hasMemory ? '✓' : '+'}
          </span>
        </button>
        <button type="button" className="agent-bottom-slot-btn" onClick={() => onOpenSlot('tools')}>
          <span className="agent-bottom-slot-label">Tool</span>
          <span className={`agent-bottom-slot-plus ${connected.toolsCount > 0 ? 'is-active' : ''}`}>
            {connected.toolsCount > 0 ? `+${connected.toolsCount}` : '+'}
          </span>
        </button>
        <button type="button" className="agent-bottom-slot-btn" onClick={() => onOpenSlot('output')}>
          <span className="agent-bottom-slot-label">Output</span>
          <span className={`agent-bottom-slot-plus ${connected.hasOutput ? 'is-active' : ''}`}>
            {connected.hasOutput ? 'JSON' : '+'}
          </span>
        </button>
      </div>
    </div>
  );
}
