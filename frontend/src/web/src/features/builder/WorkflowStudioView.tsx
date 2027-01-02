import '@xyflow/react/dist/style.css';
import { useCallback, useEffect, useMemo, useRef, useState, type FormEvent, type KeyboardEvent } from 'react';
import {
  Background,
  BackgroundVariant,
  Controls,
  MarkerType,
  ReactFlow,
  ReactFlowProvider,
  SelectionMode,
  addEdge,
  useEdgesState,
  useNodesState,
  useReactFlow,
  type Connection,
  type Edge,
} from '@xyflow/react';
import { BrandLogo } from '../../components/ui/BrandLogo';
import { PlusIcon } from '../../components/ui/Icons';
import {
  buildReactionConfig,
  buildTriggerConfig,
  extractReactionFields,
  extractTriggerTarget,
  formatServiceLabel,
  getFallbackServiceCatalog,
} from '../../data/seedData';
import { LanguageSwitchButton, useI18n } from '../../i18n';
import {
  executeWorkflowRequest,
  fetchWorkflows,
  listCredentials,
  preflightDraftRequest,
} from '../../lib/api/client';
import type {
  AppRoute,
  ConditionOperator,
  CredentialSummary,
  ReactionSpec,
  ServiceItem,
  StepResultItem,
  ThemeMode,
  WorkflowCreateRequest,
  WorkflowResponse,
  WorkflowRunResponse,
  WorkflowUpdateRequest,
} from '../../types/api';
import { CredentialModal } from '../services/CredentialModal';
import {
  AiAgentInspector,
  DEFAULT_AGENT_CONFIG,
  parseAgentConfig,
  serializeAgentConfig,
} from './AiAgentInspector';
import { AiAgentSlotDrawer, PROVIDER_CATALOG, type AgentSlotKind } from './AiAgentSlotDrawer';
import { AiSubNodeInspector } from './AiSubNodeInspector';
import { NodeIoTabs, NodeIoViewer, type InspectorTab } from './NodeIoTabs';
import { NodePickerDrawer } from './NodePickerDrawer';
import { ReactionConfigInspector } from './ReactionConfigInspector';
import { ScheduleTriggerInspector } from './ScheduleTriggerInspector';
import {
  WebhookTriggerInspector,
  parseWebhookTarget,
  serializeWebhookTarget,
} from './WebhookTriggerInspector';
import {
  STUDIO_EDGE_TYPES,
  STUDIO_NODE_TYPES,
  type AgentConnectedSummary,
  type AiSubNodeData,
  type ConditionNodeData,
  type NodeRunState,
  type ReactionNodeData,
  type StudioEdge,
  type StudioNode,
  type TriggerNodeData,
} from './FlowNodes';

interface WorkflowStudioViewProps {
  catalog: ServiceItem[];
  theme: ThemeMode;
  editingWorkflow?: WorkflowResponse | null;
  onCreate: (payload: WorkflowCreateRequest) => Promise<void>;
  onUpdate?: (workflowId: string, payload: WorkflowUpdateRequest) => Promise<void>;
  onCancelEdit?: () => void;
  onNavigate: (route: AppRoute) => void;
}

const OPERATOR_KEYS: ConditionOperator[] = [
  'eq',
  'neq',
  'contains',
  'not_contains',
  'gt',
  'lt',
  'exists',
  'is_empty',
];

function defaultTriggerTarget(service: string, action: string): string {
  if (service === 'github') return 'Crabe-Corp/AREA';
  if (service === 'discord') return '987654321098765432';
  if (service === 'schedule') return action === 'interval' ? '60' : '0 9 * * 1-5';
  if (service === 'notion') return 'db_comptabilite_solar';
  if (service === 'jenkins') return 'solar-main-ci';
  return 'INBOX';
}

function triggerTargetPlaceholder(service: string, action: string): string {
  if (service === 'github') return 'owner/repo (ex: Crabe-Corp/AREA)';
  if (service === 'discord') return 'Channel ID (ex: 987654321098765432)';
  if (service === 'schedule') {
    return action === 'interval' ? 'Seconds (ex: 60)' : 'Cron 5 fields (ex: 0 9 * * 1-5)';
  }
  if (service === 'notion') return 'Notion database ID';
  if (service === 'jenkins') return 'Jenkins job name';
  return 'INBOX';
}

function makeEdge(source: string, target: string, sourceHandle?: string | null): StudioEdge {
  const suffix = sourceHandle ? `-${sourceHandle}` : '';
  return {
    id: `e-${source}${suffix}-${target}`,
    source,
    target,
    sourceHandle: sourceHandle ?? undefined,
    targetHandle: 'in',
    type: 'studio',
    markerEnd: { type: MarkerType.ArrowClosed },
  };
}

function slotToHandle(slot: AgentSlotKind): string {
  if (slot === 'model') return 'ai_model';
  if (slot === 'memory') return 'ai_memory';
  if (slot === 'output') return 'ai_output';
  return 'ai_tool';
}

function makeAiSubEdge(subNodeId: string, agentId: string, slot: AgentSlotKind): StudioEdge {
  return {
    id: `e-aisub-${subNodeId}-${agentId}`,
    source: subNodeId,
    target: agentId,
    sourceHandle: 'ai_out',
    targetHandle: slotToHandle(slot),
    type: 'aiSub',
  };
}

function inferProviderPreset(model: string): (typeof PROVIDER_CATALOG)[number] {
  const lower = model.toLowerCase();
  if (lower.includes('gemini')) return PROVIDER_CATALOG[0];
  if (lower.includes('claude')) return PROVIDER_CATALOG[1];
  if (lower.includes('gpt') || lower.startsWith('o1') || lower.startsWith('o3') || lower.startsWith('o4')) {
    return PROVIDER_CATALOG[2];
  }
  if (lower.includes('llama')) return PROVIDER_CATALOG[3];
  if (lower.includes('mistral')) return PROVIDER_CATALOG[4];
  if (lower.includes('deterministic')) return PROVIDER_CATALOG[5];
  return PROVIDER_CATALOG[0];
}

const AUTH_FREE_SERVICES = new Set(['schedule', 'manual', 'webhook', 'subworkflow']);

const INITIAL_NODES: StudioNode[] = [
  {
    id: 'trigger-root',
    type: 'trigger',
    position: { x: 80, y: 180 },
    data: {
      kind: 'trigger',
      service: 'manual',
      action: 'manual_trigger',
      target: '',
      runState: 'idle',
    },
  },
  {
    id: 'react-1',
    type: 'reaction',
    position: { x: 390, y: 180 },
    data: {
      kind: 'reaction',
      service: 'discord',
      reaction: 'send_message',
      target: '987654321098765432',
      template: '{{ trigger.triggered_at }}',
      runState: 'idle',
    },
  },
];

const INITIAL_EDGES: Edge[] = [makeEdge('trigger-root', 'react-1', 'out')];

function hydrateWorkflowGraph(workflow?: WorkflowResponse | null): {
  nodes: StudioNode[];
  edges: Edge[];
} {
  if (!workflow) {
    return { nodes: INITIAL_NODES, edges: INITIAL_EDGES };
  }

  const nodes: StudioNode[] = [
    {
      id: 'trigger-root',
      type: 'trigger',
      position: { x: 80, y: 180 },
      data: {
        kind: 'trigger',
        service: workflow.trigger.service,
        action: workflow.trigger.action,
        target: extractTriggerTarget(workflow.trigger),
        runState: 'idle',
      },
    },
  ];
  const edges: Edge[] = [];

  const toReactionNode = (
    spec: ReactionSpec,
    id: string,
    x: number,
    y: number,
  ): StudioNode => {
    const { target, template } = extractReactionFields(spec);
    const parsedAgent = spec.service === 'ai' ? parseAgentConfig(spec.config) : undefined;
    if (parsedAgent) {
      const subY = y + 175;
      let cursorSubX = x - 75;
      if (parsedAgent.model || spec.credential_id) {
        const preset = inferProviderPreset(parsedAgent.model || 'gemini');
        const subId = `aisub-model-${id}`;
        nodes.push({
          id: subId,
          type: 'aiSub',
          position: { x: cursorSubX, y: subY },
          data: {
            kind: 'aiSub',
            slot: 'model',
            parentAgentId: id,
            title: preset.label,
            subtitle: parsedAgent.model || preset.defaultModel,
            service: 'ai',
            logoId: preset.logoId,
            provider: preset.provider,
            model: parsedAgent.model || '',
            credentialId: spec.credential_id ?? null,
          },
        });
        edges.push(makeAiSubEdge(subId, id, 'model'));
        cursorSubX += 110;
      }
      if (parsedAgent.memory_enabled) {
        const subId = `aisub-memory-${id}`;
        const backend = parsedAgent.memory_backend ?? 'redis';
        nodes.push({
          id: subId,
          type: 'aiSub',
          position: { x: cursorSubX, y: subY },
          data: {
            kind: 'aiSub',
            slot: 'memory',
            parentAgentId: id,
            title: backend === 'simple' ? 'Simple Memory' : 'Redis Chat Memory',
            subtitle: `${parsedAgent.memory_session_id} · ${parsedAgent.memory_window} msgs`,
            service: 'memory',
            memoryBackend: backend,
            sessionId: parsedAgent.memory_session_id,
            memoryWindow: parsedAgent.memory_window,
          },
        });
        edges.push(makeAiSubEdge(subId, id, 'memory'));
        cursorSubX += 110;
      }
      parsedAgent.tools.forEach((tool, tIdx) => {
        const subId = `aisub-tool-${id}-${tIdx}`;
        nodes.push({
          id: subId,
          type: 'aiSub',
          position: { x: cursorSubX, y: subY },
          data: {
            kind: 'aiSub',
            slot: 'tools',
            parentAgentId: id,
            title: tool.service === 'database' ? 'PostgreSQL' : tool.service,
            subtitle: tool.reaction,
            service: tool.service,
            reaction: tool.reaction,
            toolName: tool.name || `${tool.service}_${tool.reaction}`,
            description: tool.description ?? '',
            credentialId: tool.credential_id ?? null,
            defaultConfig: tool.default_config ?? {},
          },
        });
        edges.push(makeAiSubEdge(subId, id, 'tools'));
        cursorSubX += 105;
      });
      if (parsedAgent.output_keys.trim()) {
        const subId = `aisub-output-${id}`;
        nodes.push({
          id: subId,
          type: 'aiSub',
          position: { x: cursorSubX, y: subY },
          data: {
            kind: 'aiSub',
            slot: 'output',
            parentAgentId: id,
            title: 'Structured Output',
            subtitle: parsedAgent.output_keys,
            service: 'output',
            outputKeys: parsedAgent.output_keys,
          },
        });
        edges.push(makeAiSubEdge(subId, id, 'output'));
      }
    }

    return {
      id,
      type: 'reaction',
      position: { x, y },
      data: {
        kind: 'reaction',
        service: spec.service,
        reaction: spec.service === 'ai' ? 'agent' : spec.reaction,
        target,
        template,
        customConfig: spec.service === 'ai' ? undefined : { ...(spec.config ?? {}) },
        credentialId: spec.credential_id ?? null,
        agentConfig: parsedAgent,
        runState: 'idle',
      },
    };
  };

  const appendExtraTriggers = (firstTargetId: string | null) => {
    const extras = workflow.extra_triggers ?? [];
    extras.forEach((extra, idx) => {
      const extraId = `trigger-extra-${idx + 1}`;
      nodes.push({
        id: extraId,
        type: 'trigger',
        position: { x: 80, y: 180 + (idx + 1) * 115 },
        data: {
          kind: 'trigger',
          service: extra.service,
          action: extra.action,
          target: extractTriggerTarget(extra),
          credentialId: extra.credential_id ?? null,
          runState: 'idle',
        },
      });
      if (firstTargetId) {
        edges.push(makeEdge(extraId, firstTargetId, 'out'));
      }
    });
  };

  if (!workflow.condition) {
    let prevId = 'trigger-root';
    let firstTargetId: string | null = null;
    workflow.reactions.forEach((spec, idx) => {
      const nodeId = spec.id ?? `react-${idx + 1}`;
      if (idx === 0) firstTargetId = nodeId;
      nodes.push(toReactionNode(spec, nodeId, 380 + idx * 290, 180));
      edges.push(makeEdge(prevId, nodeId, 'out'));
      prevId = nodeId;
    });
    appendExtraTriggers(firstTargetId);
    return { nodes, edges };
  }

  const thenList = workflow.condition.then_reactions ?? [];
  const elseList = workflow.condition.else_reactions ?? [];
  const hasBranches = thenList.length > 0 || elseList.length > 0;
  const preReactions = hasBranches ? workflow.reactions : [];
  const effectiveThen = hasBranches ? thenList : workflow.reactions;

  let prevId = 'trigger-root';
  let firstTargetId: string | null = null;
  let cursorX = 370;
  preReactions.forEach((spec, idx) => {
    const nodeId = spec.id ?? `react-pre-${idx + 1}`;
    if (idx === 0) firstTargetId = nodeId;
    nodes.push(toReactionNode(spec, nodeId, cursorX, 180));
    edges.push(makeEdge(prevId, nodeId, 'out'));
    prevId = nodeId;
    cursorX += 290;
  });

  const condId = 'cond-1';
  if (!firstTargetId) firstTargetId = condId;
  appendExtraTriggers(firstTargetId);
  nodes.push({
    id: condId,
    type: 'condition',
    position: { x: cursorX, y: 180 },
    data: {
      kind: 'condition',
      field: workflow.condition.field,
      operator: workflow.condition.operator,
      value:
        workflow.condition.value !== null && workflow.condition.value !== undefined
          ? String(workflow.condition.value)
          : '',
      runState: 'idle',
    },
  });
  edges.push(makeEdge(prevId, condId, 'out'));

  let prevThenId = condId;
  let prevThenHandle = 'true';
  effectiveThen.forEach((spec, idx) => {
    const nodeId = spec.id ?? `react-then-${idx + 1}`;
    nodes.push(
      toReactionNode(spec, nodeId, cursorX + 290 + idx * 290, elseList.length ? 115 : 180),
    );
    edges.push(makeEdge(prevThenId, nodeId, prevThenHandle));
    prevThenId = nodeId;
    prevThenHandle = 'out';
  });

  let prevElseId = condId;
  let prevElseHandle = 'false';
  elseList.forEach((spec, idx) => {
    const nodeId = spec.id ?? `react-else-${idx + 1}`;
    nodes.push(toReactionNode(spec, nodeId, cursorX + 290 + idx * 290, 265));
    edges.push(makeEdge(prevElseId, nodeId, prevElseHandle));
    prevElseId = nodeId;
    prevElseHandle = 'out';
  });

  return { nodes, edges };
}

function collectBranchReactions(
  startId: string,
  handleFilter: (handle?: string | null) => boolean,
  nodes: StudioNode[],
  edges: Edge[],
  visited: Set<string>,
): (StudioNode & { data: ReactionNodeData })[] {
  const collected: (StudioNode & { data: ReactionNodeData })[] = [];
  const queue: string[] = [];

  const mainEdges = edges.filter((e) => e.type !== 'aiSub');
  for (const edge of mainEdges) {
    if (edge.source === startId && handleFilter(edge.sourceHandle) && !visited.has(edge.target)) {
      visited.add(edge.target);
      queue.push(edge.target);
    }
  }

  while (queue.length > 0) {
    const currentId = queue.shift()!;
    const current = nodes.find((n) => n.id === currentId);
    if (!current) continue;
    if (current.data.kind === 'reaction') {
      collected.push(current as StudioNode & { data: ReactionNodeData });
    }
    for (const edge of mainEdges) {
      if (edge.source === currentId && !visited.has(edge.target)) {
        visited.add(edge.target);
        queue.push(edge.target);
      }
    }
  }

  return collected;
}

function compileGraph(nodes: StudioNode[], edges: Edge[], missingTriggerMsg: string) {
  const triggerNodes = nodes.filter(
    (n): n is StudioNode & { data: TriggerNodeData } => n.data.kind === 'trigger',
  );
  const triggerNode = triggerNodes[0];
  if (!triggerNode) {
    throw new Error(missingTriggerMsg);
  }
  const extraTriggerNodes = triggerNodes.slice(1);

  let conditionNode: (StudioNode & { data: ConditionNodeData }) | null = null;
  const preReactions: (StudioNode & { data: ReactionNodeData })[] = [];
  const visited = new Set<string>(triggerNodes.map((t) => t.id));
  const queue: string[] = triggerNodes.map((t) => t.id);

  const mainEdges = edges.filter((e) => e.type !== 'aiSub');
  while (queue.length > 0) {
    const currentId = queue.shift()!;
    const outgoing = mainEdges.filter((e) => e.source === currentId);

    for (const edge of outgoing) {
      if (visited.has(edge.target)) continue;
      visited.add(edge.target);
      const next = nodes.find((n) => n.id === edge.target);
      if (!next) continue;

      if (next.data.kind === 'condition' && !conditionNode) {
        conditionNode = next as StudioNode & { data: ConditionNodeData };
      } else if (next.data.kind === 'reaction') {
        preReactions.push(next as StudioNode & { data: ReactionNodeData });
        queue.push(next.id);
      }
    }
  }

  const thenReactions = conditionNode
    ? collectBranchReactions(
        conditionNode.id,
        (h) => !h || h === 'true',
        nodes,
        edges,
        visited,
      )
    : [];
  const elseReactions = conditionNode
    ? collectBranchReactions(
        conditionNode.id,
        (h) => h === 'false',
        nodes,
        edges,
        visited,
      )
    : [];

  return {
    triggerNode,
    triggerNodes,
    extraTriggerNodes,
    conditionNode,
    preReactions,
    thenReactions,
    elseReactions,
    allReactions: [...preReactions, ...thenReactions, ...elseReactions],
  };
}

function StudioInner({
  catalog,
  theme,
  editingWorkflow,
  onCreate,
  onUpdate,
  onCancelEdit,
}: WorkflowStudioViewProps) {
  const { dict, locale, fmt } = useI18n();
  const { screenToFlowPosition } = useReactFlow();
  const canvasShellRef = useRef<HTMLDivElement>(null);
  const initialGraph = useMemo(() => hydrateWorkflowGraph(editingWorkflow), [editingWorkflow]);
  const [nodes, setNodes, onNodesChange] = useNodesState<StudioNode>(initialGraph.nodes);
  const [edges, setEdges, onEdgesChange] = useEdgesState<Edge>(initialGraph.edges);

  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [pickerSource, setPickerSource] = useState<{ id: string; handle?: string } | null>(null);
  const [pickerEdgeId, setPickerEdgeId] = useState<string | null>(null);
  const [pickerPosition, setPickerPosition] = useState<{
    x: number;
    y: number;
    flowPos?: { x: number; y: number };
  } | null>(null);
  const [contextMenu, setContextMenu] = useState<{
    x: number;
    y: number;
    flowPos: { x: number; y: number };
  } | null>(null);
  const [showPicker, setShowPicker] = useState(false);
  const [pickerSearch, setPickerSearch] = useState('');
  const [pickerCategory, setPickerCategory] = useState<'root' | 'apps' | 'triggers' | 'trigger_apps'>('root');
  const [panelWidth, setPanelWidth] = useState(380);
  const [isResizing, setIsResizing] = useState(false);

  function startPanelResize(e: React.PointerEvent<HTMLDivElement>) {
    e.preventDefault();
    const startX = e.clientX;
    const startWidth = panelWidth;
    setIsResizing(true);

    const onMove = (moveEvent: PointerEvent) => {
      const delta = startX - moveEvent.clientX;
      setPanelWidth(Math.min(640, Math.max(300, startWidth + delta)));
    };
    const onUp = () => {
      setIsResizing(false);
      window.removeEventListener('pointermove', onMove);
      window.removeEventListener('pointerup', onUp);
    };

    window.addEventListener('pointermove', onMove);
    window.addEventListener('pointerup', onUp);
  }

  const [name, setName] = useState(editingWorkflow?.name ?? dict.studio.defaultRoutineName);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const dryRunRef = useRef<() => Promise<void>>(async () => {});
  const [testing, setTesting] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [vaultCredentials, setVaultCredentials] = useState<CredentialSummary[]>([]);
  const [credModalForNode, setCredModalForNode] = useState<{
    nodeId: string;
    service: string;
  } | null>(null);
  const [agentDrawerSlot, setAgentDrawerSlot] = useState<{
    nodeId: string;
    slot: AgentSlotKind;
  } | null>(null);
  const [switchActionForNode, setSwitchActionForNode] = useState<{
    nodeId: string;
    initialService: string | null;
  } | null>(null);
  const [allWorkflows, setAllWorkflows] = useState<WorkflowResponse[]>([]);
  const [lastRun, setLastRun] = useState<WorkflowRunResponse | null>(null);
  const [executingLive, setExecutingLive] = useState(false);
  const [inspectorTab, setInspectorTab] = useState<InspectorTab>('parameters');

  useEffect(() => {
    let cancelled = false;
    fetchWorkflows()
      .then((res) => {
        if (!cancelled) setAllWorkflows(res.items);
      })
      .catch(() => {
        /* ignore offline/mock */
      });
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    let active = true;
    void listCredentials()
      .then((items) => {
        if (active) setVaultCredentials(items);
      })
      .catch(() => {
        // Ignore in offline/demo mode
      });
    return () => {
      active = false;
    };
  }, []);

  const mergedCatalog = useMemo(() => {
    const existing = new Set(catalog.map((s) => s.name));
    const builtIns = getFallbackServiceCatalog(locale).filter(
      (s) => AUTH_FREE_SERVICES.has(s.name) && !existing.has(s.name),
    );
    return [...catalog, ...builtIns];
  }, [catalog, locale]);

  const triggerServices = useMemo(
    () => mergedCatalog.filter((s) => s.actions.length > 0),
    [mergedCatalog],
  );
  const reactionServices = useMemo(
    () => mergedCatalog.filter((s) => s.reactions.length > 0),
    [mergedCatalog],
  );

  const triggerNode = useMemo(
    () =>
      nodes.find(
        (n): n is StudioNode & { data: TriggerNodeData } => n.data.kind === 'trigger',
      ),
    [nodes],
  );

  const availableFields = useMemo(() => {
    const allTriggers = nodes.filter(
      (n): n is StudioNode & { data: TriggerNodeData } => n.data.kind === 'trigger',
    );
    if (allTriggers.length === 0) return ['title', 'author', 'url'];
    const merged = new Set<string>();
    for (const trig of allTriggers) {
      const srv = triggerServices.find((s) => s.name === trig.data.service);
      const act = srv?.actions.find((a) => a.name === trig.data.action);
      for (const f of act?.outputFields ?? ['title', 'author', 'url']) {
        merged.add(f);
      }
    }
    return Array.from(merged);
  }, [nodes, triggerServices]);

  const selectedNodeIds = useMemo(
    () => nodes.filter((n) => n.selected).map((n) => n.id),
    [nodes],
  );

  const selectedNode = useMemo(
    () =>
      selectedNodeIds.length <= 1 && selectedId
        ? nodes.find((n) => n.id === selectedId) ?? null
        : null,
    [nodes, selectedId, selectedNodeIds.length],
  );

  const resolveSource = useCallback((): { id: string; handle: string } => {
    if (pickerSource) {
      return { id: pickerSource.id, handle: pickerSource.handle ?? 'out' };
    }
    const leaf = [...nodes].reverse().find((n) => !edges.some((e) => e.source === n.id));
    const base = leaf ?? triggerNode ?? nodes[0];
    return {
      id: base.id,
      handle: base.data.kind === 'condition' ? 'true' : 'out',
    };
  }, [edges, nodes, pickerSource, triggerNode]);

  function closePicker() {
    setShowPicker(false);
    setPickerSource(null);
    setPickerEdgeId(null);
    setPickerPosition(null);
    setContextMenu(null);
    setPickerSearch('');
    setPickerCategory('root');
  }

  function addTriggerNode(serviceName: string, actionName?: string) {
    const srv = triggerServices.find((s) => s.name === serviceName);
    const defaultActionMap: Record<string, string> = {
      manual: 'manual_trigger',
      webhook: 'incoming_http',
      subworkflow: 'called_by_workflow',
      schedule: 'cron',
    };
    const nextAction =
      actionName ?? srv?.actions[0]?.name ?? defaultActionMap[serviceName] ?? '';
    const nextTarget =
      serviceName === 'webhook'
        ? serializeWebhookTarget(parseWebhookTarget(''))
        : defaultTriggerTarget(serviceName, nextAction);

    const existingTriggers = nodes.filter((n) => n.type === 'trigger');
    const maxY = existingTriggers.reduce((acc, n) => Math.max(acc, n.position.y), 65);
    const newId =
      existingTriggers.length === 0
        ? 'trigger-root'
        : `trigger-${crypto.randomUUID().slice(0, 8)}`;

    const pos = contextMenu?.flowPos
      ? contextMenu.flowPos
      : {
          x: existingTriggers[0]?.position.x ?? 80,
          y: existingTriggers.length === 0 ? 180 : maxY + 115,
        };

    const newNode: StudioNode = {
      id: newId,
      type: 'trigger',
      position: pos,
      data: {
        kind: 'trigger',
        service: serviceName,
        action: nextAction,
        credentialId: null,
        target: nextTarget,
        runState: 'idle',
      },
    };

    const firstDownstream =
      nodes.find((n) => n.type === 'reaction') ?? nodes.find((n) => n.type === 'condition');
    setNodes((prev) => [...prev, newNode]);
    if (firstDownstream) {
      setEdges((prev) => [...prev, makeEdge(newId, firstDownstream.id, 'out')]);
    }
    setSelectedId(newId);
    setErrorMsg(null);
    closePicker();
  }

  function switchTriggerService(serviceName: string) {
    const srv = triggerServices.find((s) => s.name === serviceName);
    const defaultActionMap: Record<string, string> = {
      manual: 'manual_trigger',
      webhook: 'incoming_http',
      subworkflow: 'called_by_workflow',
      schedule: 'cron',
    };
    const nextAction = srv?.actions[0]?.name ?? defaultActionMap[serviceName] ?? '';
    const nextTarget =
      serviceName === 'webhook'
        ? serializeWebhookTarget(parseWebhookTarget(''))
        : defaultTriggerTarget(serviceName, nextAction);

    if (triggerNode) {
      updateNodeData(triggerNode.id, {
        service: serviceName,
        action: nextAction,
        credentialId: null,
        target: nextTarget,
      });
      closePicker();
      setSelectedId(triggerNode.id);
      setErrorMsg(null);
      return;
    }

    const newTriggerId = 'trigger-root';
    const newTrigger: StudioNode = {
      id: newTriggerId,
      type: 'trigger',
      position: { x: 80, y: 180 },
      data: {
        kind: 'trigger',
        service: serviceName,
        action: nextAction,
        credentialId: null,
        target: nextTarget,
        runState: 'idle',
      },
    };
    const orphanTarget = nodes.find(
      (n) => n.data.kind !== 'trigger' && !edges.some((e) => e.target === n.id),
    );
    setNodes((prev) => [newTrigger, ...prev]);
    if (orphanTarget) {
      setEdges((prev) => [...prev, makeEdge(newTriggerId, orphanTarget.id, 'out')]);
    }
    closePicker();
    setSelectedId(newTriggerId);
    setErrorMsg(null);
  }

  function addReaction(
    serviceName: string,
    reactionName?: string,
    overrideDefaultConfig?: Record<string, unknown>,
  ) {
    const srv = reactionServices.find((s) => s.name === serviceName) ?? reactionServices[0];
    if (!srv || srv.reactions.length === 0) return;

    const isAi = srv.name === 'ai';
    const picked =
      (reactionName ? srv.reactions.find((r) => r.name === reactionName) : null) ??
      (isAi ? srv.reactions.find((r) => r.name === 'agent') : null) ??
      srv.reactions[0];
    const baseDefaultCfg = { ...(picked.defaultConfig ?? {}), ...(overrideDefaultConfig ?? {}) };
    const defaults = Object.values(baseDefaultCfg).map((v) =>
      typeof v === 'string' ? v : JSON.stringify(v),
    );
    const targetEdge = pickerEdgeId ? edges.find((e) => e.id === pickerEdgeId) ?? null : null;
    const src = targetEdge
      ? { id: targetEdge.source, handle: targetEdge.sourceHandle ?? 'out' }
      : resolveSource();
    const srcNode = nodes.find((n) => n.id === src.id);
    const dstNode = targetEdge ? nodes.find((n) => n.id === targetEdge.target) : null;
    const newId = `react-${crypto.randomUUID()}`; // Date.now() collided on two adds in the same ms

    const yOffset = src.handle === 'false' ? 85 : srcNode?.data.kind === 'condition' ? -60 : 0;
    const position = targetEdge && srcNode && dstNode
      ? {
          x: Math.round((srcNode.position.x + dstNode.position.x) / 2),
          y: Math.round((srcNode.position.y + dstNode.position.y) / 2),
        }
      : contextMenu?.flowPos
        ? contextMenu.flowPos
        : pickerPosition?.flowPos
          ? pickerPosition.flowPos
          : {
              x: (srcNode?.position.x ?? 100) + 290,
              y: (srcNode?.position.y ?? 180) + yOffset,
            };

    const newNode: StudioNode = {
      id: newId,
      type: 'reaction',
      position,
      data: {
        kind: 'reaction',
        service: srv.name,
        reaction: isAi ? 'agent' : picked.name,
        target: defaults[0] ?? '',
        template: defaults[1] ?? defaults[0] ?? '{{ trigger.title }}',
        customConfig: isAi ? undefined : baseDefaultCfg,
        agentConfig: isAi ? { ...DEFAULT_AGENT_CONFIG, tools: [] } : undefined,
        runState: 'idle',
      },
    };

    if (targetEdge) {
      setNodes((prev) => [
        ...prev.map((n) =>
          n.id === targetEdge.target
            ? { ...n, position: { x: n.position.x + 260, y: n.position.y } }
            : n,
        ),
        newNode,
      ]);
      setEdges((prev) => [
        ...prev.filter((e) => e.id !== targetEdge.id),
        makeEdge(targetEdge.source, newId, targetEdge.sourceHandle),
        makeEdge(newId, targetEdge.target, 'out'),
      ]);
    } else {
      setNodes((prev) => [...prev, newNode]);
      setEdges((prev) => [...prev, makeEdge(src.id, newId, src.handle)]);
    }
    closePicker();
    setSelectedId(newId);
    setErrorMsg(null);
  }

  function addCondition() {
    const existing = nodes.find((n) => n.data.kind === 'condition');
    if (existing) {
      closePicker();
      setSelectedId(existing.id);
      return;
    }

    const targetEdge = pickerEdgeId ? edges.find((e) => e.id === pickerEdgeId) ?? null : null;
    const src = targetEdge
      ? { id: targetEdge.source, handle: targetEdge.sourceHandle ?? 'out' }
      : resolveSource();
    const srcNode = nodes.find((n) => n.id === src.id);
    const dstNode = targetEdge ? nodes.find((n) => n.id === targetEdge.target) : null;
    const newId = `cond-${crypto.randomUUID()}`; // Date.now() collided on two adds in the same ms

    const position = targetEdge && srcNode && dstNode
      ? {
          x: Math.round((srcNode.position.x + dstNode.position.x) / 2),
          y: Math.round((srcNode.position.y + dstNode.position.y) / 2),
        }
      : contextMenu?.flowPos
        ? contextMenu.flowPos
        : pickerPosition?.flowPos
          ? pickerPosition.flowPos
          : {
              x: (srcNode?.position.x ?? 80) + 290,
              y: srcNode?.position.y ?? 180,
            };

    const condNode: StudioNode = {
      id: newId,
      type: 'condition',
      position,
      data: {
        kind: 'condition',
        field: `trigger.${availableFields[0] ?? 'title'}`,
        operator: 'contains',
        value: 'feat',
        runState: 'idle',
      },
    };

    const existingOut = targetEdge ?? edges.find((e) => e.source === src.id);
    setNodes((prev) =>
      targetEdge
        ? [
            ...prev.map((n) =>
              n.id === targetEdge.target
                ? { ...n, position: { x: n.position.x + 260, y: n.position.y } }
                : n,
            ),
            condNode,
          ]
        : [...prev, condNode],
    );
    if (existingOut) {
      setEdges((prev) => [
        ...prev.filter((e) => e.id !== existingOut.id),
        makeEdge(src.id, newId, src.handle),
        makeEdge(newId, existingOut.target, 'true'),
      ]);
    } else {
      setEdges((prev) => [...prev, makeEdge(src.id, newId, src.handle)]);
    }

    closePicker();
    setSelectedId(newId);
  }

  const handleQuickAppend = useCallback((sourceId: string, sourceHandle?: string) => {
    setAgentDrawerSlot(null);
    setSwitchActionForNode(null);
    setPickerEdgeId(null);
    setPickerPosition(null);
    setPickerSource({ id: sourceId, handle: sourceHandle });
    setShowPicker(true);
  }, []);

  const handleInsertOnEdge = useCallback((edgeId: string) => {
    setAgentDrawerSlot(null);
    setSwitchActionForNode(null);
    setPickerSource(null);
    setPickerPosition(null);
    setPickerEdgeId(edgeId);
    setShowPicker(true);
  }, []);

  const handleDeleteEdge = useCallback(
    (edgeId: string) => {
      setEdges((prev) => prev.filter((e) => e.id !== edgeId));
    },
    [setEdges],
  );

  const pickerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!showPicker && !selectedId && !contextMenu && !agentDrawerSlot && !switchActionForNode) return;
    function onKeyDown(e: globalThis.KeyboardEvent) {
      if (e.key !== 'Escape') return;
      if (contextMenu) {
        setContextMenu(null);
        return;
      }
      if (agentDrawerSlot) {
        setAgentDrawerSlot(null);
        return;
      }
      if (switchActionForNode) {
        setSwitchActionForNode(null);
        return;
      }
      if (showPicker) {
        setShowPicker(false);
        return;
      }
      if (selectedId) {
        setSelectedId(null);
      }
    }
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [agentDrawerSlot, contextMenu, selectedId, showPicker, switchActionForNode]);

  useEffect(() => {
    if (!showPicker) return;
    const firstItem = pickerRef.current?.querySelector<HTMLButtonElement>('[role="menuitem"]');
    firstItem?.focus();
  }, [showPicker]);

  function handlePickerKeyDown(e: KeyboardEvent<HTMLDivElement>) {
    const items = Array.from(
      e.currentTarget.querySelectorAll<HTMLButtonElement>('[role="menuitem"]'),
    );
    if (items.length === 0) return;
    const currentIdx = items.indexOf(document.activeElement as HTMLButtonElement);
    if (e.key === 'ArrowDown') {
      e.preventDefault();
      items[(currentIdx + 1) % items.length]?.focus();
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      items[(currentIdx - 1 + items.length) % items.length]?.focus();
    } else if (e.key === 'Home') {
      e.preventDefault();
      items[0]?.focus();
    } else if (e.key === 'End') {
      e.preventDefault();
      items[items.length - 1]?.focus();
    }
  }

  const handleQuickToggleDisable = useCallback((nodeId: string) => {
    setNodes((prev) =>
      prev.map((n) =>
        n.id === nodeId
          ? ({ ...n, data: { ...n.data, disabled: !n.data.disabled } } as StudioNode)
          : n,
      ),
    );
  }, [setNodes]);

  const handleQuickDelete = useCallback(
    (nodeId: string) => {
      setNodes((prev) => {
        const orphanSubIds = new Set(
          prev
            .filter((n) => n.type === 'aiSub' && n.data.parentAgentId === nodeId)
            .map((n) => n.id),
        );
        return prev.filter((n) => n.id !== nodeId && !orphanSubIds.has(n.id));
      });
      setEdges((prev) =>
        prev.filter((e) => e.source !== nodeId && e.target !== nodeId),
      );
      setSelectedId((prev) => (prev === nodeId ? null : prev));
    },
    [setEdges, setNodes],
  );

  const handleOpenAgentSlot = useCallback((nodeId: string, slot: AgentSlotKind) => {
    setShowPicker(false);
    setSwitchActionForNode(null);
    setContextMenu(null);
    setSelectedId(nodeId);
    setAgentDrawerSlot({ nodeId, slot });
  }, []);

  const attachAiSubNode = useCallback(
    (
      agentId: string,
      slot: AgentSlotKind,
      subData: {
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
      },
    ) => {
      const agentNode = nodes.find((n) => n.id === agentId);
      if (!agentNode) return;
      const isSingleton = slot !== 'tools';
      const existingForAgent = nodes.filter(
        (n): n is StudioNode & { data: AiSubNodeData } =>
          n.type === 'aiSub' && n.data.parentAgentId === agentId,
      );
      const existingSameSlot = isSingleton
        ? existingForAgent.find((n) => n.data.slot === slot)
        : undefined;

      const slotXOffsets: Record<AgentSlotKind, number> = {
        model: -60,
        memory: 50,
        tools: 145,
        output: 245,
      };
      const existingToolsCount = existingForAgent.filter((n) => n.data.slot === 'tools').length;
      const pos = existingSameSlot
        ? existingSameSlot.position
        : {
            x:
              agentNode.position.x +
              slotXOffsets[slot] +
              (slot === 'tools' ? existingToolsCount * 105 : 0),
            y: agentNode.position.y + 175,
          };

      const newId = existingSameSlot ? existingSameSlot.id : `aisub-${slot}-${crypto.randomUUID().slice(0, 8)}`;
      const newNode: StudioNode = {
        id: newId,
        type: 'aiSub',
        position: pos,
        data: {
          ...subData,
          kind: 'aiSub',
          slot,
          parentAgentId: agentId,
        },
      };

      setNodes((prev) =>
        existingSameSlot
          ? prev.map((n) => (n.id === existingSameSlot.id ? newNode : n))
          : [...prev, newNode],
      );
      setEdges((prev) => {
        const edge = makeAiSubEdge(newId, agentId, slot);
        if (prev.some((e) => e.source === newId && e.target === agentId && e.type === 'aiSub')) {
          return prev;
        }
        return [...prev, edge];
      });
      setSelectedId(newId);
    },
    [nodes, setEdges, setNodes],
  );

  const agentConnectedById = useMemo(() => {
    const map = new Map<string, AgentConnectedSummary>();
    const nodeById = new Map(nodes.map((n) => [n.id, n]));
    for (const edge of edges) {
      if (edge.type !== 'aiSub') continue;
      const src = nodeById.get(edge.source);
      if (!src || src.type !== 'aiSub') continue;
      const entry = map.get(edge.target) ?? {
        hasModel: false,
        hasMemory: false,
        toolsCount: 0,
        hasOutput: false,
      };
      if (src.data.slot === 'model') entry.hasModel = true;
      else if (src.data.slot === 'memory') entry.hasMemory = true;
      else if (src.data.slot === 'tools') entry.toolsCount += 1;
      else if (src.data.slot === 'output') entry.hasOutput = true;
      map.set(edge.target, entry);
    }
    return map;
  }, [edges, nodes]);

  const nodesWithCallbacks = useMemo(
    () =>
      nodes.map((node) => {
        if (node.type === 'aiSub') {
          return {
            ...node,
            data: {
              ...node.data,
              onQuickDelete: handleQuickDelete,
            },
          } as StudioNode;
        }
        return {
          ...node,
          data: {
            ...node.data,
            ...(node.type === 'reaction' && node.data.service === 'ai'
              ? { agentConnected: agentConnectedById.get(node.id) }
              : {}),
            onQuickAppend: handleQuickAppend,
            onQuickExecute: () => void dryRunRef.current(),
            onQuickToggleDisable: handleQuickToggleDisable,
            onQuickDelete: handleQuickDelete,
            onOpenAgentSlot: handleOpenAgentSlot,
          },
        } as StudioNode;
      }),
    [
      agentConnectedById,
      handleOpenAgentSlot,
      handleQuickAppend,
      handleQuickDelete,
      handleQuickToggleDisable,
      nodes,
    ],
  );

  const edgesWithCallbacks = useMemo(
    () =>
      edges.map((edge) => ({
        ...edge,
        type: edge.type === 'aiSub' ? 'aiSub' : 'studio',
        data: {
          ...edge.data,
          onInsertOnEdge: handleInsertOnEdge,
          onDeleteEdge: handleDeleteEdge,
        },
      })) as StudioEdge[],
    [edges, handleDeleteEdge, handleInsertOnEdge],
  );

  const onConnect = useCallback(
    (connection: Connection) => {
      if (!connection.source || !connection.target || connection.source === connection.target) {
        return;
      }
      const isAiSubConn =
        connection.sourceHandle === 'ai_out' ||
        Boolean(connection.targetHandle?.startsWith('ai_'));
      setEdges((eds) =>
        addEdge(
          isAiSubConn
            ? {
                ...connection,
                type: 'aiSub',
              }
            : {
                ...connection,
                type: 'studio',
                markerEnd: { type: MarkerType.ArrowClosed },
              },
          eds,
        ),
      );
    },
    [setEdges],
  );

  function updateNodeData(
    nodeId: string,
    patch:
      | Partial<TriggerNodeData>
      | Partial<ConditionNodeData>
      | Partial<ReactionNodeData>
      | Partial<AiSubNodeData>,
  ) {
    setNodes((prev) =>
      prev.map((n) =>
        n.id === nodeId ? ({ ...n, data: { ...n.data, ...patch } } as StudioNode) : n,
      ),
    );
  }

  function removeNode(nodeId: string) {
    const target = nodes.find((n) => n.id === nodeId);
    if (!target) return;

    const incoming = edges.find((e) => e.target === nodeId);
    const outgoing = edges.filter((e) => e.source === nodeId);

    setNodes((prev) => prev.filter((n) => n.id !== nodeId));
    setEdges((prev) => [
      ...prev.filter((e) => e.source !== nodeId && e.target !== nodeId),
      ...(incoming
        ? outgoing.map((out) => makeEdge(incoming.source, out.target, incoming.sourceHandle))
        : []),
    ]);
    setSelectedId(null);
  }

  function removeSelectedNodes() {
    if (selectedNodeIds.length === 0) return;
    const toDelete = new Set(selectedNodeIds);
    setNodes((prev) => prev.filter((n) => !toDelete.has(n.id)));
    setEdges((prev) => prev.filter((e) => !toDelete.has(e.source) && !toDelete.has(e.target)));
    setSelectedId(null);
  }

  function toReactionSpec(r: StudioNode & { data: ReactionNodeData }): ReactionSpec {
    const isAiAgent = r.data.service === 'ai';
    if (!isAiAgent) {
      const hasCustom = Boolean(
        r.data.customConfig && Object.keys(r.data.customConfig).length > 0,
      );
      return {
        id: r.id,
        service: r.data.service,
        reaction: r.data.reaction,
        credential_id: r.data.credentialId || null,
        config: hasCustom
          ? { ...(r.data.customConfig ?? {}) }
          : buildReactionConfig(
              r.data.service,
              r.data.reaction,
              r.data.target,
              r.data.template,
            ),
      };
    }

    const baseCfg = r.data.agentConfig ?? DEFAULT_AGENT_CONFIG;
    const connectedSubs = edges
      .filter((e) => e.type === 'aiSub' && e.target === r.id)
      .map((e) => nodes.find((n) => n.id === e.source))
      .filter((n): n is StudioNode & { data: AiSubNodeData } => Boolean(n && n.type === 'aiSub'));

    const modelSub = connectedSubs.find((n) => n.data.slot === 'model');
    const memorySub = connectedSubs.find((n) => n.data.slot === 'memory');
    const outputSub = connectedSubs.find((n) => n.data.slot === 'output');
    const toolSubs = connectedSubs.filter((n) => n.data.slot === 'tools');

    const mergedConfig = {
      ...baseCfg,
      model: modelSub ? (modelSub.data.model ?? '') : baseCfg.model,
      memory_enabled: Boolean(memorySub),
      memory_backend: memorySub?.data.memoryBackend ?? 'redis',
      memory_session_id: memorySub?.data.sessionId ?? baseCfg.memory_session_id,
      memory_window: memorySub?.data.memoryWindow ?? baseCfg.memory_window,
      output_keys: outputSub ? (outputSub.data.outputKeys ?? '') : '',
      tools: toolSubs.map((t) => ({
        name: t.data.toolName || `${t.data.service}_${t.data.reaction ?? ''}`,
        service: t.data.service,
        reaction: t.data.reaction ?? '',
        description: t.data.description,
        credential_id: t.data.credentialId ?? null,
        default_config: t.data.defaultConfig ?? {},
      })),
    };

    return {
      id: r.id,
      service: 'ai',
      reaction: 'agent',
      credential_id: modelSub?.data.credentialId ?? r.data.credentialId ?? null,
      config: serializeAgentConfig(mergedConfig),
    };
  }

  function buildDraftPayload(): WorkflowCreateRequest {
    const {
      triggerNode: root,
      extraTriggerNodes,
      conditionNode,
      preReactions,
      thenReactions,
      elseReactions,
      allReactions,
    } = compileGraph(nodes, edges, dict.studio.errors.missingTrigger);

    if (allReactions.length === 0) {
      throw new Error(dict.studio.errors.missingReaction);
    }

    const builtPre = preReactions.map(toReactionSpec);
    const builtThen = thenReactions.map(toReactionSpec);
    const builtElse = elseReactions.map(toReactionSpec);
    const builtAll = allReactions.map(toReactionSpec);

    const toTrigSpec = (t: StudioNode & { data: TriggerNodeData }) => ({
      service: t.data.service,
      action: t.data.action,
      credential_id: t.data.credentialId || null,
      config: buildTriggerConfig(t.data.service, t.data.action, t.data.target),
    });

    return {
      name: name.trim() || dict.studio.defaultRoutineName,
      description: `${formatServiceLabel(root.data.service, locale)} → ${builtAll
        .map((r) => formatServiceLabel(r.service, locale))
        .join(' → ')}`,
      enabled: editingWorkflow ? editingWorkflow.enabled : true,
      trigger: toTrigSpec(root),
      extra_triggers: extraTriggerNodes.map(toTrigSpec),
      condition: conditionNode
        ? {
            field: conditionNode.data.field.trim(),
            operator: conditionNode.data.operator,
            value:
              conditionNode.data.operator === 'exists' ||
              conditionNode.data.operator === 'is_empty'
                ? null
                : conditionNode.data.value.trim(),
            then_reactions: builtThen,
            else_reactions: builtElse,
          }
        : null,
      reactions: conditionNode ? builtPre : builtAll,
    };
  }

  async function handleExecuteLive() {
    if (!editingWorkflow) {
      setErrorMsg("Enregistre d'abord le workflow avant de l'exécuter en réel.");
      return;
    }
    setErrorMsg(null);
    setExecutingLive(true);
    try {
      const draft = buildDraftPayload();
      if (onUpdate) {
        await onUpdate(editingWorkflow.id, draft);
      }
      setNodes((prev) =>
        prev.map((n) =>
          n.type === 'aiSub' ? n : ({ ...n, data: { ...n.data, runState: 'running' } } as StudioNode),
        ),
      );
      const res = await executeWorkflowRequest(editingWorkflow.id, {});
      setLastRun(res);

      const stepById = new Map<string, StepResultItem>(
        (res.step_results ?? []).map((st) => [st.step_id, st]),
      );
      setNodes((prev) =>
        prev.map((n) => {
          if (n.type === 'aiSub') return n;
          if (n.type === 'trigger') {
            return { ...n, data: { ...n.data, runState: 'success' } } as StudioNode;
          }
          const st = stepById.get(n.id);
          if (!st) {
            return { ...n, data: { ...n.data, runState: 'idle' } } as StudioNode;
          }
          const runState: NodeRunState = st.status === 'failed' ? 'error' : 'success';
          return { ...n, data: { ...n.data, runState } } as StudioNode;
        }),
      );
      if (res.status === 'failed' && res.error_message) {
        setErrorMsg(res.error_message);
      }
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Échec de l'exécution du workflow.");
      setNodes((prev) =>
        prev.map((n) =>
          n.type === 'aiSub' ? n : ({ ...n, data: { ...n.data, runState: 'idle' } } as StudioNode),
        ),
      );
    } finally {
      setExecutingLive(false);
    }
  }

  async function handleDryRun() {
    setErrorMsg(null);
    try {
      const { triggerNode: root, conditionNode, allReactions } = compileGraph(
        nodes,
        edges,
        dict.studio.errors.missingTrigger,
      );

      if (allReactions.length > 0) {
        const draft = buildDraftPayload();
        try {
          const report = await preflightDraftRequest(draft);
          if (!report.ok && report.blocking_errors[0]) {
            throw new Error(report.blocking_errors[0].message);
          }
        } catch (preflightErr) {
          if (!(preflightErr instanceof TypeError)) {
            throw preflightErr;
          }
        }
      }

      const ids = [
        root.id,
        ...(conditionNode ? [conditionNode.id] : []),
        ...allReactions.map((r) => r.id),
      ];

      setTesting(true);
      setEdges((eds) => eds.map((e) => ({ ...e, animated: true })));

      ids.forEach((id, idx) => {
        window.setTimeout(() => {
          setNodes((prev) =>
            prev.map((n) =>
              n.id === id
                ? ({ ...n, data: { ...n.data, runState: 'running' as NodeRunState } } as StudioNode)
                : n,
            ),
          );
        }, idx * 250);
        window.setTimeout(() => {
          setNodes((prev) =>
            prev.map((n) =>
              n.id === id
                ? ({ ...n, data: { ...n.data, runState: 'success' as NodeRunState } } as StudioNode)
                : n,
            ),
          );
        }, idx * 250 + 210);
      });

      window.setTimeout(() => {
        setEdges((eds) => eds.map((e) => ({ ...e, animated: false })));
        setTesting(false);
      }, ids.length * 250 + 260);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : dict.studio.errors.incompleteFlow);
    }
  }

  useEffect(() => {
    dryRunRef.current = handleDryRun;
  });

  async function handleSave(e: FormEvent) {
    e.preventDefault();
    setErrorMsg(null);

    try {
      const draft = buildDraftPayload();
      setSubmitting(true);
      if (editingWorkflow && onUpdate) {
        await onUpdate(editingWorkflow.id, {
          name: draft.name,
          description: draft.description,
          enabled: editingWorkflow.enabled,
          trigger: draft.trigger,
          condition: draft.condition,
          clear_condition: draft.condition === null,
          reactions: draft.reactions,
        });
      } else {
        await onCreate(draft);
      }
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : dict.studio.errors.saveFailed);
    } finally {
      setSubmitting(false);
    }
  }

  const showTriggerOnlyPicker: boolean =
    showPicker && (pickerCategory === 'triggers' || pickerCategory === 'trigger_apps');

  return (
    <section className="studio-page" aria-label={dict.studio.pageAria}>
      <h1 className="sr-only">{dict.studio.pageAria}</h1>
      <form className="studio-bar" onSubmit={handleSave}>
        <input
          aria-label={dict.studio.nameAria}
          className="studio-title-input"
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder={dict.studio.namePlaceholder}
        />

        <div className="studio-actions">
          <LanguageSwitchButton />

          {editingWorkflow && onCancelEdit && (
            <button type="button" className="ghost-btn" onClick={onCancelEdit}>
              {dict.common.new}
            </button>
          )}

          <button
            type="button"
            className="ghost-btn"
            aria-haspopup="menu"
            aria-expanded={showPicker}
            onClick={() => {
              setAgentDrawerSlot(null);
              setSwitchActionForNode(null);
              setPickerSource(null);
              setPickerEdgeId(null);
              setPickerPosition(null);
              setShowPicker((v) => !v);
            }}
          >
            <PlusIcon />
            <span>{dict.studio.nodeBtn}</span>
          </button>

          <button
            type="button"
            className="ghost-btn"
            onClick={() => void handleDryRun()}
            disabled={testing || executingLive}
          >
            {testing ? dict.studio.testingBtn : dict.studio.testBtn}
          </button>

          {editingWorkflow && (
            <button
              type="button"
              className="studio-execute-btn"
              onClick={() => void handleExecuteLive()}
              disabled={executingLive || testing}
            >
              {executingLive ? 'Exécution…' : '▶ Execute'}
            </button>
          )}

          <button type="submit" className="primary-btn" disabled={submitting}>
            {submitting
              ? dict.studio.savingBtn
              : editingWorkflow
                ? dict.studio.updateBtn
                : dict.studio.saveBtn}
          </button>
        </div>
      </form>

      {errorMsg && (
        <div
          role="alert"
          className="error-summary"
          style={{
            position: 'fixed',
            bottom: 24,
            left: '50%',
            transform: 'translateX(-50%)',
            zIndex: 40,
            margin: 0,
            display: 'inline-flex',
            alignItems: 'center',
            gap: 12,
            maxWidth: 'min(560px, calc(100vw - 32px))',
            boxShadow: '0 12px 32px rgba(0, 0, 0, 0.35)',
          }}
        >
          <span>{errorMsg}</span>
          <button
            type="button"
            className="ghost-btn"
            aria-label={dict.common.close}
            style={{ padding: '2px 6px', minHeight: 'auto' }}
            onClick={() => setErrorMsg(null)}
          >
            ×
          </button>
        </div>
      )}

      <div className="studio-canvas-shell" ref={canvasShellRef}>
        <ReactFlow
          className={theme}
          nodes={nodesWithCallbacks}
          edges={edgesWithCallbacks}
          nodeTypes={STUDIO_NODE_TYPES}
          edgeTypes={STUDIO_EDGE_TYPES}
          proOptions={{ hideAttribution: true }}
          onNodesChange={onNodesChange}
          onEdgesChange={onEdgesChange}
          onConnect={onConnect}
          onNodeClick={(e, node) => {
            if (e.shiftKey || e.metaKey || e.ctrlKey) {
              setSelectedId(null);
              return;
            }
            setSelectedId(node.id);
            setAgentDrawerSlot(null);
            setSwitchActionForNode(null);
            closePicker();
          }}
          selectionOnDrag
          selectionMode={SelectionMode.Partial}
          panOnDrag={[1]}
          panOnScroll
          panActivationKeyCode="Space"
          multiSelectionKeyCode={['Shift', 'Meta', 'Control']}
          onPaneClick={() => {
            setSelectedId(null);
            setAgentDrawerSlot(null);
            setSwitchActionForNode(null);
            closePicker();
          }}
          onPaneContextMenu={(e) => {
            e.preventDefault();
            const rect = canvasShellRef.current?.getBoundingClientRect();
            const relX = rect ? e.clientX - rect.left : 16;
            const relY = rect ? e.clientY - rect.top : 16;
            const clampedX = rect
              ? Math.min(Math.max(12, relX), Math.max(12, rect.width - 236))
              : relX;
            const clampedY = rect
              ? Math.min(Math.max(12, relY), Math.max(12, rect.height - 300))
              : relY;
            setShowPicker(false);
            setPickerSource(null);
            setPickerEdgeId(null);
            setContextMenu({
              x: clampedX,
              y: clampedY,
              flowPos: screenToFlowPosition({ x: e.clientX, y: e.clientY }),
            });
          }}
          fitView
          fitViewOptions={{ padding: 0.35, maxZoom: 1.05 }}
          deleteKeyCode={['Backspace', 'Delete']}
        >
          <Background
            variant={BackgroundVariant.Dots}
            gap={22}
            size={1.2}
            color="var(--color-outline-soft)"
          />
          <Controls showInteractive={false} />
        </ReactFlow>

        {selectedNodeIds.length > 1 && (
          <div
            role="toolbar"
            aria-label={locale === 'en' ? 'Multi-node selection actions' : 'Actions sur la sélection'}
            style={{
              position: 'absolute',
              bottom: 20,
              left: '50%',
              transform: 'translateX(-50%)',
              zIndex: 12,
              display: 'inline-flex',
              alignItems: 'center',
              gap: 10,
              padding: '8px 14px',
              borderRadius: 12,
              border: '1px solid var(--color-outline-soft)',
              background: 'var(--color-surface)',
              boxShadow: '0 12px 32px rgba(0, 0, 0, 0.35)',
            }}
          >
            <span style={{ fontSize: 13, fontWeight: 600 }}>
              {locale === 'en'
                ? `${selectedNodeIds.length} nodes selected`
                : `${selectedNodeIds.length} nœuds sélectionnés`}
            </span>
            <button
              type="button"
              className="danger-btn"
              style={{ padding: '6px 12px', fontSize: 12.5 }}
              onClick={removeSelectedNodes}
            >
              {dict.common.delete} ({selectedNodeIds.length})
            </button>
            <button
              type="button"
              className="ghost-btn"
              style={{ padding: '6px 10px', fontSize: 12.5 }}
              onClick={() => {
                setNodes((prev) => prev.map((n) => (n.selected ? { ...n, selected: false } : n)));
                setSelectedId(null);
              }}
            >
              {locale === 'en' ? 'Clear' : 'Désélectionner'}
            </button>
          </div>
        )}

        {!triggerNode && (
          <button
            type="button"
            className="studio-empty-trigger-cta"
            onClick={() => {
              setSelectedId(null);
              setPickerSource(null);
              setPickerEdgeId(null);
              setPickerSearch('');
              setPickerCategory('triggers');
              setShowPicker(true);
            }}
          >
            <span className="studio-empty-trigger-box" aria-hidden="true">
              <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round">
                <line x1="12" y1="5" x2="12" y2="19" />
                <line x1="5" y1="12" x2="19" y2="12" />
              </svg>
            </span>
            <span className="studio-empty-trigger-label">
              {locale === 'en' ? 'Add first step…' : 'Ajouter un déclencheur…'}
            </span>
          </button>
        )}

        {contextMenu && (
          <div
            className="studio-context-menu"
            role="menu"
            aria-label={dict.studio.pickerAria}
            style={{ left: contextMenu.x, top: contextMenu.y }}
          >
            {triggerServices.length > 0 && (
              <>
                <p className="studio-picker-section-title">{dict.studio.nodeTitles.trigger}</p>
                {triggerServices.map((srv) => (
                  <button
                    key={`ctx-trig-${srv.name}`}
                    type="button"
                    role="menuitem"
                    className="studio-context-item"
                    onClick={() => addTriggerNode(srv.name)}
                  >
                    <BrandLogo service={srv.name} size={16} />
                    <span>{srv.displayName ?? formatServiceLabel(srv.name, locale)}</span>
                  </button>
                ))}
                <div className="studio-picker-divider" />
              </>
            )}

            <p className="studio-picker-section-title">{locale === 'en' ? 'AI' : 'IA'}</p>
            <button
              type="button"
              role="menuitem"
              className="studio-context-item"
              onClick={() => addReaction('ai', 'agent')}
            >
              <BrandLogo service="ai" size={16} />
              <span>AI Agent</span>
            </button>

            <div className="studio-picker-divider" />
            <p className="studio-picker-section-title">{dict.studio.nodeTitles.reaction}</p>
            {reactionServices
              .filter((srv) => srv.name !== 'ai')
              .map((srv) => (
                <button
                  key={`ctx-react-${srv.name}`}
                  type="button"
                  role="menuitem"
                  className="studio-context-item"
                  onClick={() => addReaction(srv.name)}
                >
                  <BrandLogo service={srv.name} size={16} />
                  <span>{srv.displayName ?? formatServiceLabel(srv.name, locale)}</span>
                </button>
              ))}

            <div className="studio-picker-divider" />
            <button
              type="button"
              role="menuitem"
              className="studio-context-item"
              onClick={addCondition}
            >
              <strong style={{ width: 18, fontSize: 11, color: 'var(--color-running)' }}>
                {dict.studio.ifBadge}
              </strong>
              <span>{dict.studio.conditionItem}</span>
            </button>
          </div>
        )}

        {agentDrawerSlot && (
          <AiAgentSlotDrawer
            slot={agentDrawerSlot.slot}
            width={panelWidth}
            catalog={reactionServices}
            credentials={vaultCredentials}
            onAttachModel={(payload) =>
              attachAiSubNode(agentDrawerSlot.nodeId, 'model', {
                title: payload.title,
                subtitle: payload.model,
                service: 'ai',
                logoId: payload.logoId,
                provider: payload.provider,
                model: payload.model,
                credentialId: payload.credentialId,
              })
            }
            onAttachMemory={(payload) =>
              attachAiSubNode(agentDrawerSlot.nodeId, 'memory', {
                title: payload.title,
                subtitle: 'default · 12 msgs',
                service: 'memory',
                memoryBackend: payload.backend,
                sessionId: 'default',
                memoryWindow: 12,
              })
            }
            onAttachTool={(payload) =>
              attachAiSubNode(agentDrawerSlot.nodeId, 'tools', {
                title: payload.service === 'database' ? 'PostgreSQL' : payload.service,
                subtitle: payload.reaction,
                service: payload.service,
                reaction: payload.reaction,
                toolName: `${payload.service}_${payload.reaction}`,
                description: payload.description,
                credentialId: payload.credentialId,
                defaultConfig: {},
              })
            }
            onAttachOutput={(keys) =>
              attachAiSubNode(agentDrawerSlot.nodeId, 'output', {
                title: 'Structured Output',
                subtitle: keys || 'JSON',
                service: 'output',
                outputKeys: keys,
              })
            }
            onClose={() => setAgentDrawerSlot(null)}
          />
        )}

        {!agentDrawerSlot && switchActionForNode && (
          <NodePickerDrawer
            title="Changer d'action"
            width={panelWidth}
            services={reactionServices}
            allowCondition={false}
            initialService={switchActionForNode.initialService}
            onSelectAction={(svc, react, defCfg) => {
              const isAi = svc === 'ai';
              updateNodeData(switchActionForNode.nodeId, {
                service: svc,
                reaction: isAi ? 'agent' : react,
                credentialId: null,
                customConfig: isAi ? undefined : { ...(defCfg ?? {}) },
                agentConfig: isAi ? { ...DEFAULT_AGENT_CONFIG, tools: [] } : undefined,
              });
              setSwitchActionForNode(null);
            }}
            onClose={() => setSwitchActionForNode(null)}
          />
        )}

        {!agentDrawerSlot && !switchActionForNode && showPicker && !showTriggerOnlyPicker && (
          <NodePickerDrawer
            title={dict.studio.pickerAria}
            width={panelWidth}
            services={reactionServices}
            triggerServices={triggerServices}
            allowCondition={!nodes.some((n) => n.type === 'condition')}
            onSelectCondition={addCondition}
            onSelectTrigger={(svc, act) => addTriggerNode(svc, act)}
            onSelectAction={(svc, react, defCfg) => addReaction(svc, react, defCfg)}
            onClose={closePicker}
          />
        )}

        {!agentDrawerSlot && !switchActionForNode && showTriggerOnlyPicker && (
          <aside
            ref={pickerRef}
            className="studio-panel"
            style={{ width: panelWidth }}
            role="menu"
            aria-label={dict.studio.pickerAria}
            onKeyDown={handlePickerKeyDown}
          >
            <div
              className={`studio-resize-handle ${isResizing ? 'is-dragging' : ''}`}
              onPointerDown={startPanelResize}
              aria-hidden="true"
            />
            <div className="studio-panel-header">
              <div className="studio-panel-header-left">
                {pickerCategory !== 'root' && !pickerSearch.trim() && (
                  <button
                    type="button"
                    className="studio-icon-btn"
                    aria-label="Back"
                    onClick={() =>
                      setPickerCategory(pickerCategory === 'trigger_apps' ? 'triggers' : 'root')
                    }
                  >
                    <svg width="14" height="14" viewBox="0 0 16 16" fill="none" aria-hidden="true">
                      <path
                        d="M10 3.5 5.5 8l4.5 4.5"
                        stroke="currentColor"
                        strokeWidth="1.6"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                      />
                    </svg>
                  </button>
                )}
                <div>
                  <h2 className="studio-panel-title">
                    {pickerCategory === 'apps' && !pickerSearch.trim()
                      ? dict.studio.nodeTitles.reaction
                      : pickerCategory === 'triggers' && !pickerSearch.trim()
                        ? locale === 'en'
                          ? 'What triggers this workflow?'
                          : "Qu'est-ce qui déclenche ce workflow ?"
                        : pickerCategory === 'trigger_apps' && !pickerSearch.trim()
                          ? locale === 'en'
                            ? 'On app event'
                            : "Sur un événement d'app"
                          : dict.studio.pickerAria}
                  </h2>
                </div>
              </div>
              <button
                type="button"
                className="studio-icon-btn"
                aria-label={dict.common.close}
                onClick={closePicker}
              >
                <svg width="14" height="14" viewBox="0 0 16 16" fill="none" aria-hidden="true">
                  <path
                    d="M4 4l8 8M12 4l-8 8"
                    stroke="currentColor"
                    strokeWidth="1.6"
                    strokeLinecap="round"
                  />
                </svg>
              </button>
            </div>

            <div className="studio-panel-body">
              <div className="studio-search-box">
                <span className="studio-search-icon" aria-hidden="true">
                  <svg width="14" height="14" viewBox="0 0 16 16" fill="none">
                    <circle cx="7" cy="7" r="4.75" stroke="currentColor" strokeWidth="1.5" />
                    <path
                      d="m10.75 10.75 3 3"
                      stroke="currentColor"
                      strokeWidth="1.5"
                      strokeLinecap="round"
                    />
                  </svg>
                </span>
                <input
                  type="search"
                  className="studio-search-input"
                  value={pickerSearch}
                  onChange={(e) => setPickerSearch(e.target.value)}
                  placeholder="Search nodes..."
                  autoFocus
                />
              </div>

              {(() => {
                const query = pickerSearch.trim().toLowerCase();
                if (query) {
                  const matchingTriggers =
                    !pickerEdgeId && !pickerSource
                      ? triggerServices.filter(
                          (s) =>
                            s.name.toLowerCase().includes(query) ||
                            (s.displayName ?? '').toLowerCase().includes(query) ||
                            s.actions.some(
                              (a) =>
                                a.name.toLowerCase().includes(query) ||
                                a.description.toLowerCase().includes(query),
                            ),
                        )
                      : [];
                  const matchingReactions = reactionServices.filter(
                    (s) =>
                      s.name.toLowerCase().includes(query) ||
                      (s.displayName ?? '').toLowerCase().includes(query) ||
                      s.reactions.some(
                        (r) =>
                          r.name.toLowerCase().includes(query) ||
                          r.description.toLowerCase().includes(query),
                      ),
                  );
                  const showCond =
                    'condition if else branch flow'.includes(query) ||
                    dict.studio.conditionItem.toLowerCase().includes(query);

                  return (
                    <div className="studio-picker-list">
                      {matchingTriggers.length > 0 && (
                        <>
                          <p className="studio-picker-section-title">
                            {dict.studio.nodeTitles.trigger}
                          </p>
                          {matchingTriggers.map((srv) => (
                            <button
                              key={`trig-${srv.name}`}
                              type="button"
                              role="menuitem"
                              className="studio-picker-row"
                              onClick={() => switchTriggerService(srv.name)}
                            >
                              <span className="studio-picker-row-icon">
                                <BrandLogo service={srv.name} size={18} />
                              </span>
                              <div className="studio-picker-row-text">
                                <p className="studio-picker-row-title">
                                  {srv.displayName ?? formatServiceLabel(srv.name, locale)}
                                </p>
                                <p className="studio-picker-row-desc">
                                  {srv.actions.map((a) => a.name).join(', ')}
                                </p>
                              </div>
                            </button>
                          ))}
                          <div className="studio-picker-divider" />
                        </>
                      )}

                      {matchingReactions.some((s) => s.name === 'ai') && (
                        <>
                          <p className="studio-picker-section-title">
                            {locale === 'en' ? 'AI' : 'IA'}
                          </p>
                          <button
                            type="button"
                            role="menuitem"
                            className="studio-picker-row"
                            onClick={() => addReaction('ai', 'agent')}
                          >
                            <span className="studio-picker-row-icon">
                              <BrandLogo service="ai" size={18} />
                            </span>
                            <div className="studio-picker-row-text">
                              <p className="studio-picker-row-title">AI Agent</p>
                              <p className="studio-picker-row-desc">
                                Model, Memory, Tools &amp; JSON Output
                              </p>
                            </div>
                          </button>
                          <div className="studio-picker-divider" />
                        </>
                      )}

                      {matchingReactions.filter((s) => s.name !== 'ai').length > 0 && (
                        <>
                          <p className="studio-picker-section-title">
                            {dict.studio.nodeTitles.reaction}
                          </p>
                          {matchingReactions
                            .filter((s) => s.name !== 'ai')
                            .map((srv) => (
                              <button
                                key={srv.name}
                                type="button"
                                role="menuitem"
                                className="studio-picker-row"
                                onClick={() => addReaction(srv.name)}
                              >
                                <span className="studio-picker-row-icon">
                                  <BrandLogo service={srv.name} size={18} />
                                </span>
                                <div className="studio-picker-row-text">
                                  <p className="studio-picker-row-title">
                                    {srv.displayName ?? formatServiceLabel(srv.name, locale)}
                                  </p>
                                  <p className="studio-picker-row-desc">
                                    {srv.reactions.map((r) => r.name).join(', ')}
                                  </p>
                                </div>
                              </button>
                            ))}
                        </>
                      )}

                      {showCond && (
                        <>
                          <div className="studio-picker-divider" />
                          <p className="studio-picker-section-title">
                            {dict.studio.nodeTitles.condition}
                          </p>
                          <button
                            type="button"
                            role="menuitem"
                            className="studio-picker-row"
                            onClick={addCondition}
                          >
                            <span className="studio-picker-row-icon">
                              <strong style={{ fontSize: 11, color: 'var(--color-running)' }}>
                                {dict.studio.ifBadge}
                              </strong>
                            </span>
                            <div className="studio-picker-row-text">
                              <p className="studio-picker-row-title">{dict.studio.conditionItem}</p>
                              <p className="studio-picker-row-desc">IF / ELSE</p>
                            </div>
                          </button>
                        </>
                      )}
                    </div>
                  );
                }

                if (pickerCategory === 'apps') {
                  return (
                    <div className="studio-picker-list">
                      {reactionServices
                        .filter((srv) => srv.name !== 'ai')
                        .map((srv) => (
                        <button
                          key={srv.name}
                          type="button"
                          role="menuitem"
                          className="studio-picker-row"
                          onClick={() => addReaction(srv.name)}
                        >
                          <span className="studio-picker-row-icon">
                            <BrandLogo service={srv.name} size={18} />
                          </span>
                          <div className="studio-picker-row-text">
                            <p className="studio-picker-row-title">
                              {srv.displayName ?? formatServiceLabel(srv.name, locale)}
                            </p>
                            <p className="studio-picker-row-desc">
                              {srv.reactions[0]?.description ?? srv.name}
                            </p>
                          </div>
                          <span className="studio-picker-row-arrow" aria-hidden="true">
                            →
                          </span>
                        </button>
                      ))}
                    </div>
                  );
                }

                if (pickerCategory === 'triggers') {
                  const isEn = locale === 'en';
                  const appTriggerServices = triggerServices.filter(
                    (srv) => !AUTH_FREE_SERVICES.has(srv.name),
                  );
                  return (
                    <div className="studio-picker-list">
                      <button
                        type="button"
                        role="menuitem"
                        className="studio-picker-row"
                        onClick={() => switchTriggerService('manual')}
                      >
                        <span className="studio-picker-row-icon">
                          <BrandLogo service="manual" size={18} />
                        </span>
                        <div className="studio-picker-row-text">
                          <p className="studio-picker-row-title">
                            {isEn ? 'Trigger manually' : 'Déclencher manuellement'}
                          </p>
                          <p className="studio-picker-row-desc">
                            {isEn
                              ? 'Runs the flow on clicking Execute in AREA. Great for testing quickly.'
                              : 'Lance le workflow au clic sur Exécuter. Idéal pour tester rapidement.'}
                          </p>
                        </div>
                      </button>

                      {appTriggerServices.length > 0 && (
                        <button
                          type="button"
                          role="menuitem"
                          className="studio-picker-row"
                          onClick={() => setPickerCategory('trigger_apps')}
                        >
                          <span className="studio-picker-row-icon" aria-hidden="true">
                            <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
                              <path d="M4.9 19.1C1 15.2 1 8.8 4.9 4.9" />
                              <path d="M7.8 16.2c-2.3-2.3-2.3-6.1 0-8.5" />
                              <circle cx="12" cy="12" r="2" />
                              <path d="M16.2 7.8c2.3 2.3 2.3 6.1 0 8.5" />
                              <path d="M19.1 4.9C23 8.8 23 15.1 19.1 19" />
                            </svg>
                          </span>
                          <div className="studio-picker-row-text">
                            <p className="studio-picker-row-title">
                              {isEn ? 'On app event' : "Sur un événement d'app"}
                            </p>
                            <p className="studio-picker-row-desc">
                              {isEn
                                ? 'Runs when something happens in GitHub, Discord, Jenkins, Notion…'
                                : 'Démarre sur un événement GitHub, Discord, Jenkins, Notion…'}
                            </p>
                          </div>
                          <span className="studio-picker-row-arrow" aria-hidden="true">
                            →
                          </span>
                        </button>
                      )}

                      <button
                        type="button"
                        role="menuitem"
                        className="studio-picker-row"
                        onClick={() => switchTriggerService('schedule')}
                      >
                        <span className="studio-picker-row-icon">
                          <BrandLogo service="schedule" size={18} />
                        </span>
                        <div className="studio-picker-row-text">
                          <p className="studio-picker-row-title">
                            {isEn ? 'On a schedule' : 'Selon une planification'}
                          </p>
                          <p className="studio-picker-row-desc">
                            {isEn
                              ? 'Runs the flow every day, hour, or custom cron interval.'
                              : 'Lance le workflow chaque jour, heure ou intervalle Cron.'}
                          </p>
                        </div>
                      </button>

                      <button
                        type="button"
                        role="menuitem"
                        className="studio-picker-row"
                        onClick={() => switchTriggerService('webhook')}
                      >
                        <span className="studio-picker-row-icon">
                          <BrandLogo service="webhook" size={18} />
                        </span>
                        <div className="studio-picker-row-text">
                          <p className="studio-picker-row-title">
                            {isEn ? 'On webhook call' : 'Sur appel webhook'}
                          </p>
                          <p className="studio-picker-row-desc">
                            {isEn
                              ? 'Runs the flow on receiving an HTTP POST request.'
                              : "Lance le workflow à la réception d'une requête HTTP POST."}
                          </p>
                        </div>
                      </button>

                      <button
                        type="button"
                        role="menuitem"
                        className="studio-picker-row"
                        onClick={() => switchTriggerService('subworkflow')}
                      >
                        <span className="studio-picker-row-icon">
                          <BrandLogo service="subworkflow" size={18} />
                        </span>
                        <div className="studio-picker-row-text">
                          <p className="studio-picker-row-title">
                            {isEn
                              ? 'When executed by another workflow'
                              : 'Exécuté par un autre workflow'}
                          </p>
                          <p className="studio-picker-row-desc">
                            {isEn
                              ? 'Runs when called by an Execute Workflow node from another flow.'
                              : 'Démarre quand un autre workflow appelle le nœud Sous-workflow.'}
                          </p>
                        </div>
                      </button>
                    </div>
                  );
                }

                if (pickerCategory === 'trigger_apps') {
                  const appTriggerServices = triggerServices.filter(
                    (srv) => !AUTH_FREE_SERVICES.has(srv.name),
                  );
                  return (
                    <div className="studio-picker-list">
                      {appTriggerServices.map((srv) => (
                        <button
                          key={`trig-app-${srv.name}`}
                          type="button"
                          role="menuitem"
                          className="studio-picker-row"
                          onClick={() => switchTriggerService(srv.name)}
                        >
                          <span className="studio-picker-row-icon">
                            <BrandLogo service={srv.name} size={18} />
                          </span>
                          <div className="studio-picker-row-text">
                            <p className="studio-picker-row-title">
                              {srv.displayName ?? formatServiceLabel(srv.name, locale)}
                            </p>
                            <p className="studio-picker-row-desc">
                              {srv.actions[0]?.description ?? srv.name}
                            </p>
                          </div>
                          <span className="studio-picker-row-arrow" aria-hidden="true">
                            →
                          </span>
                        </button>
                      ))}
                    </div>
                  );
                }

                return (
                  <div className="studio-picker-list">
                    {!pickerEdgeId && !pickerSource && triggerServices.length > 0 && (
                      <>
                        <button
                          type="button"
                          role="menuitem"
                          className="studio-picker-row"
                          onClick={() => setPickerCategory('triggers')}
                        >
                          <span className="studio-picker-row-icon" aria-hidden="true">
                            <svg width="15" height="15" viewBox="0 0 16 16" fill="none">
                              <path
                                d="M9 1.75 3.75 9H8l-1 5.25L12.25 7H8l1-5.25Z"
                                stroke="currentColor"
                                strokeWidth="1.4"
                                strokeLinejoin="round"
                              />
                            </svg>
                          </span>
                          <div className="studio-picker-row-text">
                            <p className="studio-picker-row-title">
                              {dict.studio.nodeTitles.trigger}
                            </p>
                            <p className="studio-picker-row-desc">
                              {triggerServices
                                .map((s) => s.displayName ?? formatServiceLabel(s.name, locale))
                                .join(', ')}
                            </p>
                          </div>
                          <span className="studio-picker-row-arrow" aria-hidden="true">
                            →
                          </span>
                        </button>
                        <div className="studio-picker-divider" />
                      </>
                    )}

                    <button
                      type="button"
                      role="menuitem"
                      className="studio-picker-row"
                      onClick={() => setPickerCategory('apps')}
                    >
                      <span className="studio-picker-row-icon" aria-hidden="true">
                        <svg width="15" height="15" viewBox="0 0 16 16" fill="none">
                          <circle cx="8" cy="8" r="6" stroke="currentColor" strokeWidth="1.4" />
                          <path
                            d="M2.5 8h11M8 2c1.7 1.8 1.7 10.2 0 12M8 2C6.3 3.8 6.3 12.2 8 14"
                            stroke="currentColor"
                            strokeWidth="1.2"
                          />
                        </svg>
                      </span>
                      <div className="studio-picker-row-text">
                        <p className="studio-picker-row-title">{dict.studio.nodeTitles.reaction}</p>
                        <p className="studio-picker-row-desc">
                          {reactionServices
                            .map((s) => s.displayName ?? formatServiceLabel(s.name, locale))
                            .join(', ')}
                        </p>
                      </div>
                      <span className="studio-picker-row-arrow" aria-hidden="true">
                        →
                      </span>
                    </button>

                    <button
                      type="button"
                      role="menuitem"
                      className="studio-picker-row"
                      onClick={addCondition}
                    >
                      <span className="studio-picker-row-icon">
                        <strong style={{ fontSize: 11, color: 'var(--color-running)' }}>
                          {dict.studio.ifBadge}
                        </strong>
                      </span>
                      <div className="studio-picker-row-text">
                        <p className="studio-picker-row-title">{dict.studio.conditionItem}</p>
                        <p className="studio-picker-row-desc">IF / ELSE</p>
                      </div>
                      <span className="studio-picker-row-arrow" aria-hidden="true">
                        →
                      </span>
                    </button>
                  </div>
                );
              })()}
            </div>
          </aside>
        )}

        {selectedNode && !showPicker && !agentDrawerSlot && !switchActionForNode && (
          <aside
            className="studio-panel"
            style={{ width: panelWidth }}
            aria-label={dict.studio.drawerAria}
          >
            <div
              className={`studio-resize-handle ${isResizing ? 'is-dragging' : ''}`}
              onPointerDown={startPanelResize}
              aria-hidden="true"
            />
            <div className="studio-panel-header">
              <div className="studio-panel-header-left">
                <span className="studio-picker-row-icon">
                  {selectedNode.data.kind === 'condition' ? (
                    <strong style={{ fontSize: 11, color: 'var(--color-running)' }}>
                      {dict.studio.ifBadge}
                    </strong>
                  ) : (
                    <BrandLogo service={selectedNode.data.service} size={18} />
                  )}
                </span>
                <div style={{ minWidth: 0 }}>
                  <h2 className="studio-panel-title">
                    {selectedNode.data.kind === 'trigger'
                      ? dict.studio.nodeTitles.trigger
                      : selectedNode.data.kind === 'condition'
                        ? dict.studio.nodeTitles.condition
                        : selectedNode.data.kind === 'aiSub'
                          ? selectedNode.data.title
                          : selectedNode.data.service === 'ai'
                            ? 'AI Agent'
                            : dict.studio.nodeTitles.reaction}
                  </h2>
                  <p className="studio-panel-sub">
                    {selectedNode.data.kind === 'trigger'
                      ? `${selectedNode.data.service}.${selectedNode.data.action}`
                      : selectedNode.data.kind === 'reaction'
                        ? `${selectedNode.data.service}.${selectedNode.data.reaction}`
                        : selectedNode.data.kind === 'aiSub'
                          ? selectedNode.data.subtitle || selectedNode.data.slot
                          : selectedNode.data.field}
                  </p>
                </div>
              </div>
              <button
                type="button"
                className="studio-icon-btn"
                aria-label={dict.common.close}
                onClick={() => setSelectedId(null)}
              >
                <svg width="14" height="14" viewBox="0 0 16 16" fill="none" aria-hidden="true">
                  <path
                    d="M4 4l8 8M12 4l-8 8"
                    stroke="currentColor"
                    strokeWidth="1.6"
                    strokeLinecap="round"
                  />
                </svg>
              </button>
            </div>

            <NodeIoTabs
              activeTab={inspectorTab}
              onTabChange={setInspectorTab}
              hasInput={Boolean(lastRun)}
              hasOutput={Boolean(
                lastRun &&
                  (selectedNode.type === 'trigger' ||
                    (lastRun.step_results ?? []).some((s) => s.step_id === selectedNode.id) ||
                    (selectedNode.type === 'aiSub' &&
                      (lastRun.step_results ?? []).some(
                        (s) => s.step_id === selectedNode.data.parentAgentId,
                      ))),
              )}
              stepStatus={
                (lastRun?.step_results ?? []).find((s) => s.step_id === selectedNode.id)?.status ??
                null
              }
            />

            <div className="studio-panel-body">
              {inspectorTab !== 'parameters' ? (
                (() => {
                  const steps = lastRun?.step_results ?? [];
                  const directStep = steps.find((s) => s.step_id === selectedNode.id) ?? null;
                  const parentAgentStep =
                    selectedNode.type === 'aiSub'
                      ? (steps.find((s) => s.step_id === selectedNode.data.parentAgentId) ?? null)
                      : null;

                  let ioData: unknown = null;
                  let stepForMeta: StepResultItem | null = directStep;

                  if (inspectorTab === 'input') {
                    if (selectedNode.type === 'trigger') {
                      ioData = lastRun?.context?.trigger ?? null;
                    } else if (directStep?.resolved_config) {
                      ioData = directStep.resolved_config;
                    } else if (parentAgentStep?.resolved_config) {
                      ioData = parentAgentStep.resolved_config;
                    } else if (lastRun?.context) {
                      ioData = lastRun.context;
                    }
                  } else {
                    if (selectedNode.type === 'trigger') {
                      ioData = lastRun?.context?.trigger ?? null;
                    } else if (selectedNode.type === 'aiSub') {
                      stepForMeta = parentAgentStep;
                      const outObj = parentAgentStep?.output ?? null;
                      if (selectedNode.data.slot === 'tools' && outObj && Array.isArray(outObj.tool_calls)) {
                        ioData = outObj.tool_calls.filter(
                          (tc: Record<string, unknown>) =>
                            tc.service === selectedNode.data.service &&
                            tc.reaction === selectedNode.data.reaction,
                        );
                      } else {
                        ioData = outObj;
                      }
                    } else if (directStep) {
                      ioData = directStep.output ?? null;
                    }
                  }

                  return (
                    <NodeIoViewer
                      mode={inspectorTab}
                      data={ioData}
                      stepResult={stepForMeta}
                      executing={executingLive}
                      canExecute={Boolean(editingWorkflow)}
                      onExecute={() => void handleExecuteLive()}
                    />
                  );
                })()
              ) : (
                <>
              {selectedNode.data.kind === 'trigger' && (
                <>
                  <div className="studio-field-section">
                    <span className="form-label">{dict.studio.fields.service}</span>
                    <div className="studio-service-grid">
                      {triggerServices.map((s) => (
                        <button
                          key={s.name}
                          type="button"
                          className={`studio-service-chip ${selectedNode.data.service === s.name ? 'is-active' : ''}`}
                          onClick={() => {
                            const nextAction = s.actions[0]?.name ?? '';
                            updateNodeData(selectedNode.id, {
                              service: s.name,
                              action: nextAction,
                              credentialId: null,
                              target: defaultTriggerTarget(s.name, nextAction),
                            });
                          }}
                        >
                          <BrandLogo service={s.name} size={16} />
                          <span>{s.displayName ?? formatServiceLabel(s.name, locale)}</span>
                        </button>
                      ))}
                    </div>
                  </div>

                  {!AUTH_FREE_SERVICES.has(selectedNode.data.service) &&
                    selectedNode.data.service !== 'ai' && (
                    <div className="studio-field-section">
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 }}>
                        <label className="form-label" htmlFor="dr-trig-cred" style={{ margin: 0 }}>
                          Credential ({formatServiceLabel(selectedNode.data.service, locale)})
                        </label>
                        <button
                          type="button"
                          className="token-chip"
                          onClick={() =>
                            setCredModalForNode({
                              nodeId: selectedNode.id,
                              service: String(selectedNode.data.service),
                            })
                          }
                        >
                          + Nouveau
                        </button>
                      </div>
                      <select
                        id="dr-trig-cred"
                        className="form-input"
                        value={selectedNode.data.credentialId ?? ''}
                        onChange={(e) =>
                          updateNodeData(selectedNode.id, {
                            credentialId: e.target.value || null,
                          })
                        }
                      >
                        <option value="">Par défaut (dernier credential actif)</option>
                        {vaultCredentials
                          .filter((c) => c.service === selectedNode.data.service)
                          .map((c) => {
                            const hint = Object.values(c.metadata).slice(0, 2).join(' · ');
                            return (
                              <option key={c.id} value={c.id}>
                                {c.label}
                                {hint ? ` (${hint})` : ''}
                              </option>
                            );
                          })}
                      </select>
                      {vaultCredentials.filter((c) => c.service === selectedNode.data.service).length === 0 && (
                        <p className="routine-trigger" style={{ marginTop: 6, fontSize: 11, color: '#f59e0b' }}>
                          Aucun credential enregistré pour ce service — clique sur « + Nouveau » sans quitter le studio.
                        </p>
                      )}
                    </div>
                  )}

                  {selectedNode.data.service !== 'schedule' &&
                    selectedNode.data.service !== 'webhook' && (
                      <div className="studio-field-section">
                        <span className="form-label">{dict.studio.fields.event}</span>
                        <div className="studio-option-list">
                          {triggerServices
                            .find((s) => s.name === selectedNode.data.service)
                            ?.actions.map((act) => (
                              <button
                                key={act.name}
                                type="button"
                                className={`studio-option-card ${selectedNode.data.action === act.name ? 'is-active' : ''}`}
                                onClick={() =>
                                  updateNodeData(selectedNode.id, {
                                    action: act.name,
                                    target: defaultTriggerTarget(
                                      String(selectedNode.data.service),
                                      act.name,
                                    ),
                                  })
                                }
                              >
                                <span className="studio-option-name">{act.description}</span>
                                <span className="studio-option-code">{act.name}</span>
                              </button>
                            ))}
                        </div>
                      </div>
                    )}

                  {selectedNode.data.service === 'manual' ? (
                    <div className="studio-field-section">
                      <p className="routine-trigger" style={{ margin: 0, fontSize: 12.5 }}>
                        {locale === 'en'
                          ? 'No configuration needed — click Execute in AREA to run this workflow on demand.'
                          : 'Aucune configuration requise — clique sur Exécuter dans AREA pour lancer ce workflow à la demande.'}
                      </p>
                    </div>
                  ) : selectedNode.data.service === 'webhook' ? (
                    <WebhookTriggerInspector
                      value={selectedNode.data.target}
                      locale={locale}
                      onChange={(serialized) =>
                        updateNodeData(selectedNode.id, { target: serialized })
                      }
                    />
                  ) : selectedNode.data.service === 'schedule' ? (
                    <ScheduleTriggerInspector
                      action={selectedNode.data.action}
                      target={selectedNode.data.target}
                      locale={locale}
                      onChange={(nextAction, nextTarget) =>
                        updateNodeData(selectedNode.id, {
                          action: nextAction,
                          target: nextTarget,
                        })
                      }
                    />
                  ) : selectedNode.data.service === 'subworkflow' ? (
                    <div className="studio-field-section">
                      <p className="routine-trigger" style={{ margin: 0, fontSize: 12.5 }}>
                        {locale === 'en'
                          ? 'Triggered automatically when another workflow invokes this workflow via Sub-Workflow → execute_workflow.'
                          : 'Déclenché automatiquement lorsqu’un autre workflow appelle celui-ci via Sous-workflow → execute_workflow.'}
                      </p>
                    </div>
                  ) : (
                    <div className="studio-field-section">
                      <label className="form-label" htmlFor="dr-trig-target">
                        {dict.studio.fields.sourceFilter}
                      </label>
                      <input
                        id="dr-trig-target"
                        className="form-input"
                        value={selectedNode.data.target}
                        placeholder={triggerTargetPlaceholder(
                          selectedNode.data.service,
                          selectedNode.data.action,
                        )}
                        onChange={(e) =>
                          updateNodeData(selectedNode.id, { target: e.target.value })
                        }
                      />
                    </div>
                  )}
                </>
              )}

              {selectedNode.data.kind === 'condition' && (
                <>
                  <div className="studio-field-section">
                    <label className="form-label" htmlFor="dr-cond-field">
                      {dict.studio.fields.field}
                    </label>
                    <select
                      id="dr-cond-field"
                      className="form-select"
                      value={selectedNode.data.field}
                      onChange={(e) =>
                        updateNodeData(selectedNode.id, { field: e.target.value })
                      }
                    >
                      {availableFields.map((f) => (
                        <option key={f} value={`trigger.${f}`}>
                          {fmt(dict.studio.triggerFieldPrefix, { field: f })}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div className="studio-field-section">
                    <label className="form-label" htmlFor="dr-cond-op">
                      {dict.studio.fields.operator}
                    </label>
                    <select
                      id="dr-cond-op"
                      className="form-select"
                      value={selectedNode.data.operator}
                      onChange={(e) =>
                        updateNodeData(selectedNode.id, {
                          operator: e.target.value as ConditionOperator,
                        })
                      }
                    >
                      {OPERATOR_KEYS.map((op) => (
                        <option key={op} value={op}>
                          {dict.studio.operators[op]}
                        </option>
                      ))}
                    </select>
                  </div>

                  {selectedNode.data.operator !== 'exists' &&
                    selectedNode.data.operator !== 'is_empty' && (
                      <div className="studio-field-section">
                        <label className="form-label" htmlFor="dr-cond-val">
                          {dict.studio.fields.value}
                        </label>
                        <input
                          id="dr-cond-val"
                          className="form-input"
                          value={selectedNode.data.value}
                          onChange={(e) =>
                            updateNodeData(selectedNode.id, { value: e.target.value })
                          }
                        />
                      </div>
                    )}

                  <div className="token-row">
                    <button
                      type="button"
                      className="token-chip"
                      onClick={() => handleQuickAppend(selectedNode.id, 'true')}
                    >
                      {dict.studio.branchThenBtn}
                    </button>
                    <button
                      type="button"
                      className="token-chip"
                      onClick={() => handleQuickAppend(selectedNode.id, 'false')}
                    >
                      {dict.studio.branchElseBtn}
                    </button>
                  </div>
                </>
              )}

              {selectedNode.type === 'aiSub' && (
                <AiSubNodeInspector
                  nodeId={selectedNode.id}
                  data={selectedNode.data}
                  credentials={vaultCredentials}
                  onChange={(patch) => updateNodeData(selectedNode.id, patch)}
                  onCreateCredential={(svc) =>
                    setCredModalForNode({ nodeId: selectedNode.id, service: svc })
                  }
                  onSwitchProvider={() =>
                    setAgentDrawerSlot({
                      nodeId: selectedNode.data.parentAgentId,
                      slot: selectedNode.data.slot,
                    })
                  }
                />
              )}

              {selectedNode.type === 'reaction' && (
                <>
                  {!AUTH_FREE_SERVICES.has(selectedNode.data.service) &&
                    selectedNode.data.service !== 'ai' && (
                    <div className="studio-field-section">
                      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 }}>
                        <label className="form-label" htmlFor="dr-react-cred" style={{ margin: 0 }}>
                          Credential ({formatServiceLabel(selectedNode.data.service, locale)})
                        </label>
                        <button
                          type="button"
                          className="token-chip"
                          onClick={() =>
                            setCredModalForNode({
                              nodeId: selectedNode.id,
                              service: String(selectedNode.data.service),
                            })
                          }
                        >
                          + Nouveau
                        </button>
                      </div>
                      <select
                        id="dr-react-cred"
                        className="form-input"
                        value={selectedNode.data.credentialId ?? ''}
                        onChange={(e) =>
                          updateNodeData(selectedNode.id, {
                            credentialId: e.target.value || null,
                          })
                        }
                      >
                        <option value="">Par défaut (dernier credential actif)</option>
                        {vaultCredentials
                          .filter((c) => c.service === selectedNode.data.service)
                          .map((c) => {
                            const hint = Object.values(c.metadata).slice(0, 2).join(' · ');
                            return (
                              <option key={c.id} value={c.id}>
                                {c.label}
                                {hint ? ` (${hint})` : ''}
                              </option>
                            );
                          })}
                      </select>
                      {vaultCredentials.filter((c) => c.service === selectedNode.data.service).length === 0 && (
                        <p className="routine-trigger" style={{ marginTop: 6, fontSize: 11, color: '#f59e0b' }}>
                          Aucun credential enregistré pour ce service — clique sur « + Nouveau » sans quitter le studio.
                        </p>
                      )}
                    </div>
                  )}

                  {selectedNode.data.service === 'ai' ? (
                    <AiAgentInspector
                      config={selectedNode.data.agentConfig ?? DEFAULT_AGENT_CONFIG}
                      connected={
                        agentConnectedById.get(selectedNode.id) ?? {
                          hasModel: false,
                          hasMemory: false,
                          toolsCount: 0,
                          hasOutput: false,
                        }
                      }
                      availableFields={availableFields}
                      onChange={(nextCfg) =>
                        updateNodeData(selectedNode.id, { agentConfig: nextCfg })
                      }
                      onOpenSlot={(slot) =>
                        setAgentDrawerSlot({ nodeId: selectedNode.id, slot })
                      }
                    />
                  ) : (
                    <ReactionConfigInspector
                      key={`${selectedNode.id}-${selectedNode.data.service}-${selectedNode.data.reaction}`}
                      service={selectedNode.data.service}
                      reaction={selectedNode.data.reaction}
                      config={
                        selectedNode.data.customConfig &&
                        Object.keys(selectedNode.data.customConfig).length > 0
                          ? selectedNode.data.customConfig
                          : buildReactionConfig(
                              selectedNode.data.service,
                              selectedNode.data.reaction,
                              selectedNode.data.target,
                              selectedNode.data.template,
                            )
                      }
                      availableTokens={[
                        ...availableFields.map((f) => `trigger.${f}`),
                        ...nodes
                          .filter(
                            (n): n is StudioNode & { data: ReactionNodeData } =>
                              n.type === 'reaction' && n.data.service === 'ai' && n.id !== selectedNode.id,
                          )
                          .flatMap((ag) => {
                            const outSub = nodes.find(
                              (s) =>
                                s.type === 'aiSub' &&
                                s.data.parentAgentId === ag.id &&
                                s.data.slot === 'output',
                            );
                            const rawKeys =
                              outSub && outSub.type === 'aiSub'
                                ? (outSub.data.outputKeys ?? '')
                                : (ag.data.agentConfig?.output_keys ?? '');
                            const parsedKeys = rawKeys
                              .split(',')
                              .map((k) => k.trim())
                              .filter(Boolean);
                            return [`${ag.id}.response`, ...parsedKeys.map((k) => `${ag.id}.${k}`)];
                          }),
                      ]}
                      workflows={allWorkflows}
                      currentWorkflowId={editingWorkflow?.id ?? null}
                      onChange={(nextCfg) => {
                        const extracted = extractReactionFields({
                          service: selectedNode.data.service,
                          reaction: selectedNode.data.reaction,
                          config: nextCfg,
                        });
                        updateNodeData(selectedNode.id, {
                          customConfig: nextCfg,
                          target: extracted.target,
                          template: extracted.template,
                        });
                      }}
                      onSwitchAction={() =>
                        setSwitchActionForNode({
                          nodeId: selectedNode.id,
                          initialService: selectedNode.data.service,
                        })
                      }
                    />
                  )}
                </>
              )}
                </>
              )}
            </div>

            <div className="studio-panel-footer">
              <button
                type="button"
                className="danger-btn"
                style={{ width: '100%' }}
                onClick={() => removeNode(selectedNode.id)}
              >
                {dict.common.delete}
              </button>
            </div>
          </aside>
        )}
      </div>

      {credModalForNode && (
        <CredentialModal
          lockedService={credModalForNode.service}
          onClose={() => setCredModalForNode(null)}
          onSaved={(saved) => {
            setVaultCredentials((prev) => [saved, ...prev.filter((c) => c.id !== saved.id)]);
            updateNodeData(credModalForNode.nodeId, { credentialId: saved.id });
            setCredModalForNode(null);
          }}
        />
      )}
    </section>
  );
}

export function WorkflowStudioView(props: WorkflowStudioViewProps) {
  return (
    <ReactFlowProvider>
      <StudioInner key={props.editingWorkflow?.id ?? 'new'} {...props} />
    </ReactFlowProvider>
  );
}
