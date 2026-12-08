import { memo } from 'react';
import {
  Handle,
  Position,
  type Node,
  type NodeProps,
  type NodeTypes,
} from '@xyflow/react';
import { ServiceGlyph, StatusIcon } from '../../components/ui/Icons';
import { formatServiceLabel, resolveServiceIcon } from '../../data/seedData';
import { useI18n } from '../../i18n';
import type { ConditionOperator } from '../../types/api';

export type NodeRunState = 'idle' | 'running' | 'success';

export interface TriggerNodeData extends Record<string, unknown> {
  kind: 'trigger';
  service: string;
  action: string;
  target: string;
  runState?: NodeRunState;
  onQuickAppend?: (sourceId: string, sourceHandle?: string) => void;
}

export interface ConditionNodeData extends Record<string, unknown> {
  kind: 'condition';
  field: string;
  operator: ConditionOperator;
  value: string;
  runState?: NodeRunState;
  onQuickAppend?: (sourceId: string, sourceHandle?: string) => void;
}

export interface ReactionNodeData extends Record<string, unknown> {
  kind: 'reaction';
  service: string;
  reaction: string;
  target: string;
  template: string;
  runState?: NodeRunState;
  onQuickAppend?: (sourceId: string, sourceHandle?: string) => void;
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

const TriggerFlowNodeComponent = ({
  id,
  data,
  selected,
}: NodeProps<Node<TriggerNodeData, 'trigger'>>) => {
  const { dict, locale } = useI18n();
  return (
    <div className={`flow-node ${selected ? 'is-selected' : ''} ${runClassOf(data.runState)}`}>
      <div className="flow-node-icon">
        <ServiceGlyph name={resolveServiceIcon(data.service)} />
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
      className={`flow-node is-condition ${selected ? 'is-selected' : ''} ${runClassOf(data.runState)}`}
    >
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
    <div className={`flow-node ${selected ? 'is-selected' : ''} ${runClassOf(data.runState)}`}>
      <Handle type="target" position={Position.Left} id="in" />

      <div className="flow-node-icon">
        <ServiceGlyph name={resolveServiceIcon(data.service)} />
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

export const STUDIO_NODE_TYPES: NodeTypes = {
  trigger: memo(TriggerFlowNodeComponent),
  condition: memo(ConditionFlowNodeComponent),
  reaction: memo(ReactionFlowNodeComponent),
};
