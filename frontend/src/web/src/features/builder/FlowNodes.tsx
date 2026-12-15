import { memo, useState } from 'react';
import {
  BaseEdge,
  EdgeLabelRenderer,
  Handle,
  Position,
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

export type NodeRunState = 'idle' | 'running' | 'success';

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

export interface ReactionNodeData extends Record<string, unknown> {
  kind: 'reaction';
  service: string;
  reaction: string;
  target: string;
  template: string;
  credentialId?: string | null;
  disabled?: boolean;
  runState?: NodeRunState;
  onQuickAppend?: (sourceId: string, sourceHandle?: string) => void;
  onQuickExecute?: () => void;
  onQuickToggleDisable?: (nodeId: string) => void;
  onQuickDelete?: (nodeId: string) => void;
}

export type StudioNode =
  | Node<TriggerNodeData, 'trigger'>
  | Node<ConditionNodeData, 'condition'>
  | Node<ReactionNodeData, 'reaction'>;

function runClassOf(state?: NodeRunState): string {
  if (state === 'running') return 'is-running';
  if (state === 'success') return 'is-success';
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
  return (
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

      {data.runState && data.runState !== 'idle' ? (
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

      {data.runState && data.runState !== 'idle' ? (
        <StatusIcon kind={data.runState} />
      ) : (
        <button
          type="button"
          className="flow-plus-btn nodrag"
          aria-label={dict.studio.flowNodes.addTrueAria}
          onClick={(e) => {
            e.stopPropagation();
            data.onQuickAppend?.(id, 'true');
          }}
        >
          {dict.studio.flowNodes.plusSymbol}
        </button>
      )}

      <Handle type="source" position={Position.Right} id="true" style={{ top: '34%' }} />
      <Handle
        type="source"
        position={Position.Right}
        id="false"
        className="is-false-branch"
        style={{ top: '70%' }}
      />
    </div>
  );
};

const ReactionFlowNodeComponent = ({
  id,
  data,
  selected,
}: NodeProps<Node<ReactionNodeData, 'reaction'>>) => {
  const { dict, locale } = useI18n();
  return (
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
      <Handle type="target" position={Position.Left} id="in" />

      <div className="flow-node-icon">
        <BrandLogo service={data.service} size={20} />
      </div>

      <div className="flow-node-content">
        <p className="flow-node-title">{formatServiceLabel(data.service, locale)}</p>
        <p className="flow-node-sub">{data.target || data.reaction}</p>
      </div>

      {data.runState && data.runState !== 'idle' ? (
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
    </div>
  );
};

export interface StudioEdgeData extends Record<string, unknown> {
  onInsertOnEdge?: (edgeId: string) => void;
  onDeleteEdge?: (edgeId: string) => void;
}

export type StudioEdge = Edge<StudioEdgeData, 'studio'>;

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
}: EdgeProps<StudioEdge>) => {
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

export const STUDIO_NODE_TYPES: NodeTypes = {
  trigger: memo(TriggerFlowNodeComponent),
  condition: memo(ConditionFlowNodeComponent),
  reaction: memo(ReactionFlowNodeComponent),
};

export const STUDIO_EDGE_TYPES: EdgeTypes = {
  studio: memo(StudioEdgeComponent),
};
