import { memo, useState } from 'react';
import {
  BaseEdge,
  EdgeLabelRenderer,
  Handle,
  Position,
  getBezierPath,
  getSmoothStepPath,
  type Edge,
  type EdgeProps,
  type EdgeTypes,
  type Node,
  type NodeProps,
  type NodeTypes,
} from '@xyflow/react';
import { BrandLogo } from '../../components/ui/BrandLogo';
import { StatusIcon } from '../../components/ui/Icons';
import { formatServiceLabel } from '../../data/seedData';
import { useI18n } from '../../i18n';
import type { ConditionOperator } from '../../types/api';
import type { AiAgentConfigState } from './AiAgentInspector';
import type { AgentSlotKind } from './AiAgentSlotDrawer';

export type NodeRunState = 'idle' | 'running' | 'success' | 'error';

export interface TriggerNodeData extends Record<string, unknown> {
  kind: 'trigger';
  service: string;
  action: string;
  target: string;
  credentialId?: string | null;
  disabled?: boolean;
  runState?: NodeRunState;
  onQuickAppend?: (sourceId: string, sourceHandle?: string) => void;
  onQuickExecute?: () => void;
  onQuickToggleDisable?: (nodeId: string) => void;
  onQuickDelete?: (nodeId: string) => void;
}

export interface ConditionNodeData extends Record<string, unknown> {
  kind: 'condition';
  field: string;
  operator: ConditionOperator;
  value: string;
  disabled?: boolean;
  runState?: NodeRunState;
  onQuickAppend?: (sourceId: string, sourceHandle?: string) => void;
  onQuickExecute?: () => void;
  onQuickToggleDisable?: (nodeId: string) => void;
  onQuickDelete?: (nodeId: string) => void;
}

export interface AgentConnectedSummary {
  hasModel: boolean;
  hasMemory: boolean;
  toolsCount: number;
  hasOutput: boolean;
}

export interface ReactionNodeData extends Record<string, unknown> {
  kind: 'reaction';
  service: string;
  reaction: string;
  target: string;
  template: string;
  customConfig?: Record<string, unknown>;
  credentialId?: string | null;
  agentConfig?: AiAgentConfigState;
  agentConnected?: AgentConnectedSummary;
  disabled?: boolean;
  runState?: NodeRunState;
  onQuickAppend?: (sourceId: string, sourceHandle?: string) => void;
  onQuickExecute?: () => void;
  onQuickToggleDisable?: (nodeId: string) => void;
  onQuickDelete?: (nodeId: string) => void;
  onOpenAgentSlot?: (nodeId: string, slot: AgentSlotKind) => void;
}

export interface AiSubNodeData extends Record<string, unknown> {
  kind: 'aiSub';
  slot: AgentSlotKind;
  parentAgentId: string;
  title: string;
  subtitle: string;
  service: string;
  logoId?: string;
  provider?: string;
  model?: string;
  credentialId?: string | null;
  memoryBackend?: 'simple' | 'redis';
  sessionId?: string;
  memoryWindow?: number;
  reaction?: string;
  toolName?: string;
  description?: string;
  defaultConfig?: Record<string, unknown>;
  outputKeys?: string;
  onQuickDelete?: (nodeId: string) => void;
}

export type StudioNode =
  | Node<TriggerNodeData, 'trigger'>
  | Node<ConditionNodeData, 'condition'>
  | Node<ReactionNodeData, 'reaction'>
  | Node<AiSubNodeData, 'aiSub'>;

function runClassOf(state?: NodeRunState): string {
  if (state === 'running') return 'is-running';
  if (state === 'success') return 'is-success';
  if (state === 'error') return 'is-error';
  return '';
}

function NodeHoverToolbar({
  id,
  disabled,
  onExecute,
  onToggleDisable,
  onDelete,
}: {
  id: string;
  disabled?: boolean;
  onExecute?: () => void;
  onToggleDisable?: (nodeId: string) => void;
  onDelete?: (nodeId: string) => void;
}) {
  return (
    <div className="flow-node-toolbar nodrag nopan" role="toolbar" aria-label="Node actions">
      <button
        type="button"
        className="flow-node-toolbar-btn"
        title="Execute"
        aria-label="Execute"
        onClick={(e) => {
          e.stopPropagation();
          onExecute?.();
        }}
      >
        <svg width="13" height="13" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true">
          <path d="M4.2 2.8 13 8l-8.8 5.2V2.8z" />
        </svg>
      </button>
      <button
        type="button"
        className={`flow-node-toolbar-btn ${disabled ? 'is-active' : ''}`}
        title={disabled ? 'Enable' : 'Disable'}
        aria-label={disabled ? 'Enable' : 'Disable'}
        onClick={(e) => {
          e.stopPropagation();
          onToggleDisable?.(id);
        }}
      >
        <svg width="13" height="13" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" aria-hidden="true">
          <path d="M8 2.2v5" />
          <path d="M4.6 4.2a5 5 0 1 0 6.8 0" />
        </svg>
      </button>
      <button
        type="button"
        className="flow-node-toolbar-btn is-danger"
        title="Delete"
        aria-label="Delete"
        onClick={(e) => {
          e.stopPropagation();
          onDelete?.(id);
        }}
      >
        <svg width="13" height="13" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
          <path d="M3 4.5h10M6.2 4.5V3.2c0-.4.3-.7.7-.7h2.2c.4 0 .7.3.7.7v1.3m-5.3 0 .5 8.3c0 .4.4.7.8.7h4.4c.4 0 .8-.3.8-.7l.5-8.3" />
        </svg>
      </button>
    </div>
  );
}

const TriggerFlowNodeComponent = ({
  id,
  data,
  selected,
}: NodeProps<Node<TriggerNodeData, 'trigger'>>) => {
  const { dict, locale } = useI18n();
  const isWebhook = data.service === 'webhook';
  return (
    <div className={isWebhook ? 'flow-subbadge-shell' : undefined}>
      <div
        className={`flow-node ${selected ? 'is-selected' : ''} ${data.disabled ? 'is-disabled' : ''} ${runClassOf(data.runState)}`}
      >
        <NodeHoverToolbar
          id={id}
          disabled={data.disabled}
          onExecute={data.onQuickExecute}
          onToggleDisable={data.onQuickToggleDisable}
          onDelete={data.onQuickDelete}
        />
        <div className="flow-node-icon">
          <BrandLogo service={data.service} size={20} />
        </div>

        <div className="flow-node-content">
          <p className="flow-node-title">{formatServiceLabel(data.service, locale)}</p>
          <p className="flow-node-sub">{data.action}</p>
        </div>

        {data.runState && data.runState !== 'idle' && data.runState !== 'error' ? (
          <StatusIcon kind={data.runState} />
        ) : (
          <button
            type="button"
            className="flow-plus-btn nodrag"
            aria-label={dict.studio.flowNodes.addNextAria}
            onClick={(e) => {
              e.stopPropagation();
              data.onQuickAppend?.(id, 'out');
            }}
          >
            {dict.studio.flowNodes.plusSymbol}
          </button>
        )}

        <Handle type="source" position={Position.Right} id="out" />
      </div>
      {isWebhook && (
        <div className="flow-node-subpill" aria-label="Webhook HTTP badge">
          <span className="flow-node-subpill-dot" aria-hidden="true" />
          <span>{data.target ? data.target.slice(0, 26) : 'HTTP Webhook'}</span>
        </div>
      )}
    </div>
  );
};

const ConditionFlowNodeComponent = ({
  id,
  data,
  selected,
}: NodeProps<Node<ConditionNodeData, 'condition'>>) => {
  const { dict } = useI18n();
  const shortField = data.field.replace(/^trigger\./, '');
  return (
    <div className="flow-cond-shell">
      <div
        className={`flow-node is-condition ${selected ? 'is-selected' : ''} ${data.disabled ? 'is-disabled' : ''} ${runClassOf(data.runState)}`}
      >
        <NodeHoverToolbar
          id={id}
          disabled={data.disabled}
          onExecute={data.onQuickExecute}
          onToggleDisable={data.onQuickToggleDisable}
          onDelete={data.onQuickDelete}
        />
        <Handle type="target" position={Position.Left} id="in" />

        <div className="flow-node-icon">{dict.studio.ifBadge}</div>

        <div className="flow-node-content">
          <p className="flow-node-title">{dict.studio.flowNodes.conditionTitle}</p>
          <p className="flow-node-sub">
            {shortField} {data.operator}{' '}
            {data.operator !== 'exists' && data.operator !== 'is_empty' ? data.value : ''}
          </p>
        </div>

        <div className="flow-cond-branch-btns nodrag nopan">
          <button
            type="button"
            className="flow-cond-branch-btn is-true"
            title="Add TRUE step"
            aria-label={dict.studio.flowNodes.addTrueAria}
            onClick={(e) => {
              e.stopPropagation();
              data.onQuickAppend?.(id, 'true');
            }}
          >
            T +
          </button>
          <button
            type="button"
            className="flow-cond-branch-btn is-false"
            title="Add FALSE step"
            aria-label="Add FALSE step"
            onClick={(e) => {
              e.stopPropagation();
              data.onQuickAppend?.(id, 'false');
            }}
          >
            F +
          </button>
        </div>

        <Handle type="source" position={Position.Right} id="true" className="is-true-branch" style={{ top: '30%' }} />
        <Handle
          type="source"
          position={Position.Right}
          id="false"
          className="is-false-branch"
          style={{ top: '72%' }}
        />
      </div>
    </div>
  );
};

const ReactionFlowNodeComponent = ({
  id,
  data,
  selected,
}: NodeProps<Node<ReactionNodeData, 'reaction'>>) => {
  const { dict, locale } = useI18n();
  const isAiAgent = data.service === 'ai';
  const connected = data.agentConnected ?? {
    hasModel: false,
    hasMemory: false,
    toolsCount: 0,
    hasOutput: false,
  };

  return (
    <div className={isAiAgent ? 'flow-agent-node-shell' : undefined}>
      <div
        className={`flow-node ${isAiAgent ? 'is-ai-agent' : ''} ${selected ? 'is-selected' : ''} ${data.disabled ? 'is-disabled' : ''} ${runClassOf(data.runState)}`}
      >
        <NodeHoverToolbar
          id={id}
          disabled={data.disabled}
          onExecute={data.onQuickExecute}
          onToggleDisable={data.onQuickToggleDisable}
          onDelete={data.onQuickDelete}
        />
        <Handle type="target" position={Position.Left} id="in" />

        <div className="flow-node-icon">
          <BrandLogo service={data.service} size={20} />
        </div>

        <div className="flow-node-content">
          <p className="flow-node-title">
            {isAiAgent ? 'AI Agent' : formatServiceLabel(data.service, locale)}
          </p>
          <p className="flow-node-sub">
            {isAiAgent
              ? `${connected.toolsCount} tool${connected.toolsCount > 1 ? 's' : ''}${connected.hasMemory ? ' · memory' : ''}`
              : data.target || data.reaction}
          </p>
        </div>

        {data.runState && data.runState !== 'idle' && data.runState !== 'error' ? (
          <StatusIcon kind={data.runState} />
        ) : (
          <button
            type="button"
            className="flow-plus-btn nodrag"
            aria-label={dict.studio.flowNodes.chainReactionAria}
            onClick={(e) => {
              e.stopPropagation();
              data.onQuickAppend?.(id, 'out');
            }}
          >
            {dict.studio.flowNodes.plusSymbol}
          </button>
        )}

        <Handle type="source" position={Position.Right} id="out" />

        {isAiAgent && (
          <>
            <Handle
              type="target"
              position={Position.Bottom}
              id="ai_model"
              className="flow-diamond-handle"
              style={{ left: '16%' }}
            />
            <Handle
              type="target"
              position={Position.Bottom}
              id="ai_memory"
              className="flow-diamond-handle"
              style={{ left: '40%' }}
            />
            <Handle
              type="target"
              position={Position.Bottom}
              id="ai_tool"
              className="flow-diamond-handle"
              style={{ left: '64%' }}
            />
            <Handle
              type="target"
              position={Position.Bottom}
              id="ai_output"
              className="flow-diamond-handle"
              style={{ left: '86%' }}
            />
          </>
        )}
      </div>

      {isAiAgent && (
        <div className="flow-agent-port-strip nodrag nopan" aria-label="AI Agent ports">
          <div className="flow-agent-port-col" style={{ left: '16%' }}>
            <span className="flow-agent-port-name">
              Chat Model<span className="is-req">*</span>
            </span>
            {!connected.hasModel && (
              <>
                <span className="flow-agent-stem" aria-hidden="true" />
                <button
                  type="button"
                  className="flow-agent-add-square"
                  title="Connect Chat Model"
                  aria-label="Connect Chat Model"
                  onClick={(e) => {
                    e.stopPropagation();
                    data.onOpenAgentSlot?.(id, 'model');
                  }}
                >
                  +
                </button>
              </>
            )}
          </div>

          <div className="flow-agent-port-col" style={{ left: '40%' }}>
            <span className="flow-agent-port-name">Memory</span>
            {!connected.hasMemory && (
              <>
                <span className="flow-agent-stem" aria-hidden="true" />
                <button
                  type="button"
                  className="flow-agent-add-square"
                  title="Connect Memory"
                  aria-label="Connect Memory"
                  onClick={(e) => {
                    e.stopPropagation();
                    data.onOpenAgentSlot?.(id, 'memory');
                  }}
                >
                  +
                </button>
              </>
            )}
          </div>

          <div className="flow-agent-port-col" style={{ left: '64%' }}>
            <span className="flow-agent-port-name">
              Tool
              {connected.toolsCount > 0 && (
                <button
                  type="button"
                  className="flow-agent-add-inline"
                  title="Add another Tool"
                  aria-label="Add another Tool"
                  onClick={(e) => {
                    e.stopPropagation();
                    data.onOpenAgentSlot?.(id, 'tools');
                  }}
                >
                  +
                </button>
              )}
            </span>
            {connected.toolsCount === 0 && (
              <>
                <span className="flow-agent-stem" aria-hidden="true" />
                <button
                  type="button"
                  className="flow-agent-add-square"
                  title="Add Tool"
                  aria-label="Add Tool"
                  onClick={(e) => {
                    e.stopPropagation();
                    data.onOpenAgentSlot?.(id, 'tools');
                  }}
                >
                  +
                </button>
              </>
            )}
          </div>

          <div className="flow-agent-port-col" style={{ left: '86%' }}>
            <span className="flow-agent-port-name">Output</span>
            {!connected.hasOutput && (
              <>
                <span className="flow-agent-stem" aria-hidden="true" />
                <button
                  type="button"
                  className="flow-agent-add-square"
                  title="Connect Output Parser"
                  aria-label="Connect Output Parser"
                  onClick={(e) => {
                    e.stopPropagation();
                    data.onOpenAgentSlot?.(id, 'output');
                  }}
                >
                  +
                </button>
              </>
            )}
          </div>
        </div>
      )}

      {!isAiAgent && (data.service === 'subworkflow' || data.service === 'database') && (
        <div className="flow-node-subpill" aria-label="Node badge">
          <span className="flow-node-subpill-dot" aria-hidden="true" />
          <span>
            {data.service === 'database'
              ? 'READ-ONLY SQL'
              : data.customConfig?.workflow_id
                ? `Sub-wf: ${String(data.customConfig.workflow_id).slice(0, 8)}…`
                : 'Select target workflow'}
          </span>
        </div>
      )}
    </div>
  );
};

function AiSubGlyph({ data }: { data: AiSubNodeData }) {
  if (data.slot === 'memory') {
    return (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#c4b5fd" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
        <rect x="4" y="4" width="16" height="6" rx="2" />
        <rect x="4" y="14" width="16" height="6" rx="2" />
        <circle cx="8" cy="7" r="1" fill="#c4b5fd" />
        <circle cx="8" cy="17" r="1" fill="#c4b5fd" />
      </svg>
    );
  }
  if (data.slot === 'output') {
    return (
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="#4ade80" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
        <path d="M8 4H6a2 2 0 0 0-2 2v3a2 2 0 0 1-2 2 2 2 0 0 1 2 2v3a2 2 0 0 0 2 2h2" />
        <path d="M16 4h2a2 2 0 0 1 2 2v3a2 2 0 0 0 2 2 2 2 0 0 0-2 2v3a2 2 0 0 1-2 2h-2" />
      </svg>
    );
  }
  return <BrandLogo id={data.logoId} service={data.service} size={22} />;
}

const AiSubFlowNodeComponent = ({
  id,
  data,
  selected,
}: NodeProps<Node<AiSubNodeData, 'aiSub'>>) => {
  return (
    <div className={`flow-aisub-node is-slot-${data.slot} ${selected ? 'is-selected' : ''}`}>
      <div className="flow-aisub-toolbar nodrag nopan" role="toolbar" aria-label="Sub-node actions">
        <button
          type="button"
          className="flow-node-toolbar-btn is-danger"
          title="Delete"
          aria-label="Delete"
          onClick={(e) => {
            e.stopPropagation();
            data.onQuickDelete?.(id);
          }}
        >
          <svg width="13" height="13" viewBox="0 0 16 16" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
            <path d="M3 4.5h10M6.2 4.5V3.2c0-.4.3-.7.7-.7h2.2c.4 0 .7.3.7.7v1.3m-5.3 0 .5 8.3c0 .4.4.7.8.7h4.4c.4 0 .8-.3.8-.7l.5-8.3" />
          </svg>
        </button>
      </div>

      <Handle
        type="source"
        position={Position.Top}
        id="ai_out"
        className="flow-diamond-handle is-sub-top"
      />

      <div className="flow-aisub-circle">
        <AiSubGlyph data={data} />
      </div>

      <div className="flow-aisub-caption">
        <p className="flow-aisub-title">{data.title}</p>
        {data.subtitle && <p className="flow-aisub-sub">{data.subtitle}</p>}
      </div>
    </div>
  );
};

export interface StudioEdgeData extends Record<string, unknown> {
  onInsertOnEdge?: (edgeId: string) => void;
  onDeleteEdge?: (edgeId: string) => void;
}

export type StudioEdge = Edge<StudioEdgeData, 'studio'> | Edge<StudioEdgeData, 'aiSub'>;

const StudioEdgeComponent = ({
  id,
  sourceX,
  sourceY,
  targetX,
  targetY,
  sourcePosition,
  targetPosition,
  markerEnd,
  style,
  selected,
  data,
}: EdgeProps<Edge<StudioEdgeData, 'studio'>>) => {
  const [hovered, setHovered] = useState(false);
  const [edgePath, labelX, labelY] = getSmoothStepPath({
    sourceX,
    sourceY,
    sourcePosition,
    targetX,
    targetY,
    targetPosition,
  });

  const showActions = hovered || Boolean(selected);

  return (
    <g
      className="studio-edge-group"
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
    >
      <BaseEdge id={id} path={edgePath} markerEnd={markerEnd} style={style} />
      <path
        d={edgePath}
        fill="none"
        stroke="transparent"
        strokeWidth={24}
        className="react-flow__edge-interaction"
      />
      <EdgeLabelRenderer>
        <div
          className={`studio-edge-actions nodrag nopan ${showActions ? 'is-visible' : ''}`}
          style={{
            transform: `translate(-50%, -50%) translate(${labelX}px,${labelY}px)`,
          }}
          onMouseEnter={() => setHovered(true)}
          onMouseLeave={() => setHovered(false)}
        >
          <button
            type="button"
            className="studio-edge-btn"
            aria-label="Insert node"
            title="Insert node"
            onClick={(e) => {
              e.stopPropagation();
              data?.onInsertOnEdge?.(id);
            }}
          >
            <svg width="13" height="13" viewBox="0 0 16 16" fill="none" aria-hidden="true">
              <path
                d="M8 3.25v9.5M3.25 8h9.5"
                stroke="currentColor"
                strokeWidth="1.8"
                strokeLinecap="round"
              />
            </svg>
          </button>
          <button
            type="button"
            className="studio-edge-btn is-danger"
            aria-label="Delete connection"
            title="Delete connection"
            onClick={(e) => {
              e.stopPropagation();
              data?.onDeleteEdge?.(id);
            }}
          >
            <svg width="13" height="13" viewBox="0 0 16 16" fill="none" aria-hidden="true">
              <path
                d="M3 4.5h10M6.25 4.5V3.25c0-.41.34-.75.75-.75h2c.41 0 .75.34.75.75V4.5m-5.5 0 .5 8.25c.03.42.38.75.8.75h4.9c.42 0 .77-.33.8-.75l.5-8.25M6.75 7.25v3.5M9.25 7.25v3.5"
                stroke="currentColor"
                strokeWidth="1.4"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            </svg>
          </button>
        </div>
      </EdgeLabelRenderer>
    </g>
  );
};

const AiSubEdgeComponent = ({
  id,
  sourceX,
  sourceY,
  targetX,
  targetY,
  sourcePosition,
  targetPosition,
  selected,
  data,
}: EdgeProps<Edge<StudioEdgeData, 'aiSub'>>) => {
  const [hovered, setHovered] = useState(false);
  const [edgePath, labelX, labelY] = getBezierPath({
    sourceX,
    sourceY,
    sourcePosition,
    targetX,
    targetY,
    targetPosition,
  });

  const showActions = hovered || Boolean(selected);

  return (
    <g
      className="studio-edge-group is-aisub-edge"
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
    >
      <BaseEdge
        id={id}
        path={edgePath}
        style={{
          stroke: selected || hovered ? '#a78bfa' : '#64748b',
          strokeWidth: selected || hovered ? 2 : 1.6,
          strokeDasharray: '5 4',
        }}
      />
      <path
        d={edgePath}
        fill="none"
        stroke="transparent"
        strokeWidth={20}
        className="react-flow__edge-interaction"
      />
      <EdgeLabelRenderer>
        <div
          className={`studio-edge-actions nodrag nopan ${showActions ? 'is-visible' : ''}`}
          style={{
            transform: `translate(-50%, -50%) translate(${labelX}px,${labelY}px)`,
          }}
          onMouseEnter={() => setHovered(true)}
          onMouseLeave={() => setHovered(false)}
        >
          <button
            type="button"
            className="studio-edge-btn is-danger"
            aria-label="Disconnect sub-node"
            title="Disconnect sub-node"
            onClick={(e) => {
              e.stopPropagation();
              data?.onDeleteEdge?.(id);
            }}
          >
            <svg width="12" height="12" viewBox="0 0 16 16" fill="none" aria-hidden="true">
              <path
                d="M4 4l8 8M12 4l-8 8"
                stroke="currentColor"
                strokeWidth="1.8"
                strokeLinecap="round"
              />
            </svg>
          </button>
        </div>
      </EdgeLabelRenderer>
    </g>
  );
};

export const STUDIO_NODE_TYPES: NodeTypes = {
  trigger: memo(TriggerFlowNodeComponent),
  condition: memo(ConditionFlowNodeComponent),
  reaction: memo(ReactionFlowNodeComponent),
  aiSub: memo(AiSubFlowNodeComponent),
};

export const STUDIO_EDGE_TYPES: EdgeTypes = {
  studio: memo(StudioEdgeComponent),
  aiSub: memo(AiSubEdgeComponent),
};
