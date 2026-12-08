import '@xyflow/react/dist/style.css';
import { useCallback, useMemo, useState, type FormEvent } from 'react';
import {
  Background,
  BackgroundVariant,
  Controls,
  MarkerType,
  ReactFlow,
  ReactFlowProvider,
  addEdge,
  useEdgesState,
  useNodesState,
  type Connection,
  type Edge,
} from '@xyflow/react';
import { PlusIcon, ServiceGlyph } from '../../components/ui/Icons';
import {
  buildReactionConfig,
  buildTriggerConfig,
  formatServiceLabel,
  resolveServiceIcon,
} from '../../data/seedData';
import { preflightDraftRequest } from '../../lib/api/client';
import type {
  AppRoute,
  ConditionOperator,
  ReactionSpec,
  ServiceItem,
  ThemeMode,
  WorkflowCreateRequest,
} from '../../types/api';
import {
  STUDIO_NODE_TYPES,
  type ConditionNodeData,
  type NodeRunState,
  type ReactionNodeData,
  type StudioNode,
  type TriggerNodeData,
} from './FlowNodes';

interface WorkflowStudioViewProps {
  catalog: ServiceItem[];
  theme: ThemeMode;
  onCreate: (payload: WorkflowCreateRequest) => Promise<void>;
  onNavigate: (route: AppRoute) => void;
}

const OPERATORS: { value: ConditionOperator; label: string }[] = [
  { value: 'eq', label: 'égal à' },
  { value: 'neq', label: 'différent de' },
  { value: 'contains', label: 'contient' },
  { value: 'gt', label: 'supérieur à' },
  { value: 'lt', label: 'inférieur à' },
  { value: 'exists', label: 'existe' },
];

function makeEdge(source: string, target: string, sourceHandle?: string | null): Edge {
  const suffix = sourceHandle ? `-${sourceHandle}` : '';
  return {
    id: `e-${source}${suffix}-${target}`,
    source,
    target,
    sourceHandle: sourceHandle ?? undefined,
    targetHandle: 'in',
    type: 'smoothstep',
    markerEnd: { type: MarkerType.ArrowClosed },
  };
}

const INITIAL_NODES: StudioNode[] = [
  {
    id: 'trigger-root',
    type: 'trigger',
    position: { x: 80, y: 180 },
    deletable: false,
    data: {
      kind: 'trigger',
      service: 'github',
      action: 'pull_request_opened',
      target: 'Crabe-Corp/Solar',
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
      target: '#releases',
      template: 'Nouvelle PR : {{ trigger.title }} ({{ trigger.url }})',
      runState: 'idle',
    },
  },
];

const INITIAL_EDGES: Edge[] = [makeEdge('trigger-root', 'react-1', 'out')];

function compileGraph(nodes: StudioNode[], edges: Edge[]) {
  const triggerNode = nodes.find(
    (n): n is StudioNode & { data: TriggerNodeData } => n.data.kind === 'trigger',
  );
  if (!triggerNode) {
    throw new Error('Ajoute un déclencheur au flux.');
  }

  let conditionNode: (StudioNode & { data: ConditionNodeData }) | null = null;
  const orderedReactions: (StudioNode & { data: ReactionNodeData })[] = [];
  const visited = new Set<string>([triggerNode.id]);
  const queue: string[] = [triggerNode.id];

  while (queue.length > 0) {
    const currentId = queue.shift()!;
    const current = nodes.find((n) => n.id === currentId);
    const outgoing = edges.filter((e) => {
      if (e.source !== currentId) return false;
      if (current?.data.kind === 'condition') {
        return !e.sourceHandle || e.sourceHandle === 'true';
      }
      return true;
    });

    for (const edge of outgoing) {
      if (visited.has(edge.target)) continue;
      visited.add(edge.target);
      const next = nodes.find((n) => n.id === edge.target);
      if (!next) continue;

      if (next.data.kind === 'condition' && !conditionNode) {
        conditionNode = next as StudioNode & { data: ConditionNodeData };
      } else if (next.data.kind === 'reaction') {
        orderedReactions.push(next as StudioNode & { data: ReactionNodeData });
      }
      queue.push(next.id);
    }
  }

  return { triggerNode, conditionNode, orderedReactions };
}

function StudioInner({ catalog, theme, onCreate }: WorkflowStudioViewProps) {
  const [nodes, setNodes, onNodesChange] = useNodesState<StudioNode>(INITIAL_NODES);
  const [edges, setEdges, onEdgesChange] = useEdgesState<Edge>(INITIAL_EDGES);

  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [pickerSource, setPickerSource] = useState<{ id: string; handle?: string } | null>(null);
  const [showPicker, setShowPicker] = useState(false);

  const [name, setName] = useState('Nouvelle routine');
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [testing, setTesting] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  const triggerServices = useMemo(
    () => catalog.filter((s) => s.actions.length > 0),
    [catalog],
  );
  const reactionServices = useMemo(
    () => catalog.filter((s) => s.reactions.length > 0),
    [catalog],
  );

  const triggerNode = useMemo(
    () =>
      nodes.find(
        (n): n is StudioNode & { data: TriggerNodeData } => n.data.kind === 'trigger',
      ),
    [nodes],
  );

  const availableFields = useMemo(() => {
    if (!triggerNode) return ['title', 'author', 'url'];
    const srv = triggerServices.find((s) => s.name === triggerNode.data.service);
    const act = srv?.actions.find((a) => a.name === triggerNode.data.action);
    return act?.outputFields ?? ['title', 'author', 'url'];
  }, [triggerNode, triggerServices]);

  const selectedNode = useMemo(
    () => (selectedId ? nodes.find((n) => n.id === selectedId) ?? null : null),
    [nodes, selectedId],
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

  function addReaction(serviceName: string) {
    const srv = reactionServices.find((s) => s.name === serviceName) ?? reactionServices[0];
    if (!srv || srv.reactions.length === 0) return;

    const first = srv.reactions[0];
    const defaults = Object.values(first.defaultConfig ?? {});
    const src = resolveSource();
    const srcNode = nodes.find((n) => n.id === src.id);
    const newId = `react-${Date.now().toString(36)}`;

    const newNode: StudioNode = {
      id: newId,
      type: 'reaction',
      position: {
        x: (srcNode?.position.x ?? 100) + 290,
        y: srcNode?.position.y ?? 180,
      },
      data: {
        kind: 'reaction',
        service: srv.name,
        reaction: first.name,
        target: defaults[0] ?? '#general',
        template: defaults[1] ?? defaults[0] ?? '{{ trigger.title }}',
        runState: 'idle',
      },
    };

    setNodes((prev) => [...prev, newNode]);
    setEdges((prev) => [...prev, makeEdge(src.id, newId, src.handle)]);
    setShowPicker(false);
    setPickerSource(null);
    setSelectedId(newId);
    setErrorMsg(null);
  }

  function addCondition() {
    const existing = nodes.find((n) => n.data.kind === 'condition');
    if (existing) {
      setShowPicker(false);
      setSelectedId(existing.id);
      return;
    }

    const src = resolveSource();
    const srcNode = nodes.find((n) => n.id === src.id);
    const newId = `cond-${Date.now().toString(36)}`;

    const condNode: StudioNode = {
      id: newId,
      type: 'condition',
      position: {
        x: (srcNode?.position.x ?? 80) + 290,
        y: srcNode?.position.y ?? 180,
      },
      data: {
        kind: 'condition',
        field: `trigger.${availableFields[0] ?? 'title'}`,
        operator: 'contains',
        value: 'feat',
        runState: 'idle',
      },
    };

    const existingOut = edges.find((e) => e.source === src.id);
    setNodes((prev) => [...prev, condNode]);
    if (existingOut) {
      setEdges((prev) => [
        ...prev.filter((e) => e.id !== existingOut.id),
        makeEdge(src.id, newId, src.handle),
        makeEdge(newId, existingOut.target, 'true'),
      ]);
    } else {
      setEdges((prev) => [...prev, makeEdge(src.id, newId, src.handle)]);
    }

    setShowPicker(false);
    setPickerSource(null);
    setSelectedId(newId);
  }

  const handleQuickAppend = useCallback((sourceId: string, sourceHandle?: string) => {
    setPickerSource({ id: sourceId, handle: sourceHandle });
    setShowPicker(true);
  }, []);

  const nodesWithCallbacks = useMemo(
    () =>
      nodes.map((node) => ({
        ...node,
        data: { ...node.data, onQuickAppend: handleQuickAppend },
      })) as StudioNode[],
    [handleQuickAppend, nodes],
  );

  const onConnect = useCallback(
    (connection: Connection) => {
      if (!connection.source || !connection.target || connection.source === connection.target) {
        return;
      }
      setEdges((eds) =>
        addEdge(
          {
            ...connection,
            type: 'smoothstep',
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
    patch: Partial<TriggerNodeData> | Partial<ConditionNodeData> | Partial<ReactionNodeData>,
  ) {
    setNodes((prev) =>
      prev.map((n) =>
        n.id === nodeId ? ({ ...n, data: { ...n.data, ...patch } } as StudioNode) : n,
      ),
    );
  }

  function removeNode(nodeId: string) {
    const target = nodes.find((n) => n.id === nodeId);
    if (!target || target.data.kind === 'trigger') return;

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

  function buildDraftPayload(): WorkflowCreateRequest {
    const { triggerNode: root, conditionNode, orderedReactions } = compileGraph(nodes, edges);
    if (orderedReactions.length === 0) {
      throw new Error('Relie au moins une réaction au déclencheur.');
    }

    const builtReactions: ReactionSpec[] = orderedReactions.map((r) => ({
      service: r.data.service,
      reaction: r.data.reaction,
      config: buildReactionConfig(
        r.data.service,
        r.data.reaction,
        r.data.target,
        r.data.template,
      ),
    }));

    return {
      name: name.trim() || 'Nouvelle routine',
      description: `${formatServiceLabel(root.data.service)} → ${builtReactions
        .map((r) => formatServiceLabel(r.service))
        .join(' → ')}`,
      enabled: true,
      trigger: {
        service: root.data.service,
        action: root.data.action,
        config: buildTriggerConfig(root.data.service, root.data.action, root.data.target),
      },
      condition: conditionNode
        ? {
            field: conditionNode.data.field.trim(),
            operator: conditionNode.data.operator,
            value:
              conditionNode.data.operator === 'exists' ||
              conditionNode.data.operator === 'is_empty'
                ? null
                : conditionNode.data.value.trim(),
          }
        : null,
      reactions: builtReactions,
    };
  }

  async function handleDryRun() {
    setErrorMsg(null);
    try {
      const { triggerNode: root, conditionNode, orderedReactions } = compileGraph(nodes, edges);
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

      const ids = [
        root.id,
        ...(conditionNode ? [conditionNode.id] : []),
        ...orderedReactions.map((r) => r.id),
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
      setErrorMsg(err instanceof Error ? err.message : 'Flux incomplet.');
    }
  }

  async function handleSave(e: FormEvent) {
    e.preventDefault();
    setErrorMsg(null);

    try {
      const draft = buildDraftPayload();
      setSubmitting(true);
      await onCreate(draft);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Impossible de créer la routine.');
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <section className="studio-page" aria-label="Studio de création de routine">
      <form className="studio-bar" onSubmit={handleSave}>
        <input
          aria-label="Nom de la routine"
          className="studio-title-input"
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="Nom de la routine..."
        />

        <div className="studio-actions">
          <button
            type="button"
            className="ghost-btn"
            aria-expanded={showPicker}
            onClick={() => {
              setPickerSource(null);
              setShowPicker((v) => !v);
            }}
          >
            <PlusIcon />
            <span>Nœud</span>
          </button>

          <button
            type="button"
            className="ghost-btn"
            onClick={handleDryRun}
            disabled={testing}
          >
            {testing ? 'Test...' : 'Tester'}
          </button>

          <button type="submit" className="primary-btn" disabled={submitting}>
            {submitting ? 'Enregistrement...' : 'Enregistrer'}
          </button>
        </div>
      </form>

      {errorMsg && (
        <div role="alert" className="error-summary" style={{ marginBottom: 0 }}>
          {errorMsg}
        </div>
      )}

      <div className="studio-canvas-shell">
        {showPicker && (
          <div className="studio-picker-popover" role="menu" aria-label="Ajouter un nœud">
            <button
              type="button"
              className="palette-item"
              onClick={addCondition}
            >
              <strong style={{ width: 24, color: 'var(--color-running)' }}>IF</strong>
              <span>Condition logique</span>
            </button>

            {reactionServices.map((srv) => (
              <button
                key={srv.name}
                type="button"
                className="palette-item"
                onClick={() => addReaction(srv.name)}
              >
                <ServiceGlyph name={resolveServiceIcon(srv.name)} />
                <span>{srv.displayName ?? formatServiceLabel(srv.name)}</span>
              </button>
            ))}
          </div>
        )}

        <ReactFlow
          className={theme}
          nodes={nodesWithCallbacks}
          edges={edges}
          nodeTypes={STUDIO_NODE_TYPES}
          onNodesChange={onNodesChange}
          onEdgesChange={onEdgesChange}
          onConnect={onConnect}
          onNodeClick={(_e, node) => {
            setSelectedId(node.id);
            setShowPicker(false);
          }}
          onPaneClick={() => {
            setSelectedId(null);
            setShowPicker(false);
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

        {selectedNode && (
          <aside className="studio-drawer" aria-label="Configuration du nœud">
            <div className="studio-drawer-header">
              <h2 className="routine-title">
                {selectedNode.data.kind === 'trigger'
                  ? 'Déclencheur'
                  : selectedNode.data.kind === 'condition'
                    ? 'Condition IF'
                    : 'Réaction'}
              </h2>
              <button
                type="button"
                className="ghost-btn"
                style={{ minHeight: 30, padding: '4px 10px' }}
                onClick={() => setSelectedId(null)}
              >
                Fermer
              </button>
            </div>

            {selectedNode.data.kind === 'trigger' && (
              <>
                <div className="form-group" style={{ marginBottom: 0 }}>
                  <label className="form-label" htmlFor="dr-trig-srv">
                    Service
                  </label>
                  <select
                    id="dr-trig-srv"
                    className="form-select"
                    value={selectedNode.data.service}
                    onChange={(e) => {
                      const srv = triggerServices.find((s) => s.name === e.target.value);
                      updateNodeData(selectedNode.id, {
                        service: e.target.value,
                        action: srv?.actions[0]?.name ?? '',
                      });
                    }}
                  >
                    {triggerServices.map((s) => (
                      <option key={s.name} value={s.name}>
                        {s.displayName ?? formatServiceLabel(s.name)}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="form-group" style={{ marginBottom: 0 }}>
                  <label className="form-label" htmlFor="dr-trig-act">
                    Événement
                  </label>
                  <select
                    id="dr-trig-act"
                    className="form-select"
                    value={selectedNode.data.action}
                    onChange={(e) =>
                      updateNodeData(selectedNode.id, { action: e.target.value })
                    }
                  >
                    {triggerServices
                      .find((s) => s.name === selectedNode.data.service)
                      ?.actions.map((act) => (
                        <option key={act.name} value={act.name}>
                          {act.description}
                        </option>
                      ))}
                  </select>
                </div>

                <div className="form-group" style={{ marginBottom: 0 }}>
                  <label className="form-label" htmlFor="dr-trig-target">
                    Source / filtre
                  </label>
                  <input
                    id="dr-trig-target"
                    className="form-input"
                    value={selectedNode.data.target}
                    onChange={(e) =>
                      updateNodeData(selectedNode.id, { target: e.target.value })
                    }
                  />
                </div>
              </>
            )}

            {selectedNode.data.kind === 'condition' && (
              <>
                <div className="form-group" style={{ marginBottom: 0 }}>
                  <label className="form-label" htmlFor="dr-cond-field">
                    Champ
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
                        trigger.{f}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="form-group" style={{ marginBottom: 0 }}>
                  <label className="form-label" htmlFor="dr-cond-op">
                    Opérateur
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
                    {OPERATORS.map((op) => (
                      <option key={op.value} value={op.value}>
                        {op.label}
                      </option>
                    ))}
                  </select>
                </div>

                {selectedNode.data.operator !== 'exists' && (
                  <div className="form-group" style={{ marginBottom: 0 }}>
                    <label className="form-label" htmlFor="dr-cond-val">
                      Valeur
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

                <button
                  type="button"
                  className="danger-btn"
                  onClick={() => removeNode(selectedNode.id)}
                >
                  Supprimer
                </button>
              </>
            )}

            {selectedNode.data.kind === 'reaction' && (
              <>
                <div className="form-group" style={{ marginBottom: 0 }}>
                  <label className="form-label" htmlFor="dr-react-srv">
                    Service
                  </label>
                  <select
                    id="dr-react-srv"
                    className="form-select"
                    value={selectedNode.data.service}
                    onChange={(e) => {
                      const srv = reactionServices.find((s) => s.name === e.target.value);
                      updateNodeData(selectedNode.id, {
                        service: e.target.value,
                        reaction: srv?.reactions[0]?.name ?? '',
                      });
                    }}
                  >
                    {reactionServices.map((s) => (
                      <option key={s.name} value={s.name}>
                        {s.displayName ?? formatServiceLabel(s.name)}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="form-group" style={{ marginBottom: 0 }}>
                  <label className="form-label" htmlFor="dr-react-act">
                    Action
                  </label>
                  <select
                    id="dr-react-act"
                    className="form-select"
                    value={selectedNode.data.reaction}
                    onChange={(e) =>
                      updateNodeData(selectedNode.id, { reaction: e.target.value })
                    }
                  >
                    {reactionServices
                      .find((s) => s.name === selectedNode.data.service)
                      ?.reactions.map((r) => (
                        <option key={r.name} value={r.name}>
                          {r.description}
                        </option>
                      ))}
                  </select>
                </div>

                <div className="form-group" style={{ marginBottom: 0 }}>
                  <label className="form-label" htmlFor="dr-react-target">
                    Destination
                  </label>
                  <input
                    id="dr-react-target"
                    className="form-input"
                    value={selectedNode.data.target}
                    onChange={(e) =>
                      updateNodeData(selectedNode.id, { target: e.target.value })
                    }
                  />
                </div>

                <div className="form-group" style={{ marginBottom: 0 }}>
                  <label className="form-label" htmlFor="dr-react-tpl">
                    Message / Données
                  </label>
                  <textarea
                    id="dr-react-tpl"
                    className="form-textarea"
                    value={selectedNode.data.template}
                    onChange={(e) =>
                      updateNodeData(selectedNode.id, { template: e.target.value })
                    }
                  />
                  <div className="token-row">
                    {availableFields.map((field) => (
                      <button
                        key={field}
                        type="button"
                        className="token-chip"
                        onClick={() =>
                          updateNodeData(selectedNode.id, {
                            template:
                              `${selectedNode.data.template} {{ trigger.${field} }}`.trim(),
                          })
                        }
                      >
                        + {field}
                      </button>
                    ))}
                  </div>
                </div>

                <button
                  type="button"
                  className="danger-btn"
                  onClick={() => removeNode(selectedNode.id)}
                >
                  Supprimer
                </button>
              </>
            )}
          </aside>
        )}
      </div>
    </section>
  );
}

export function WorkflowStudioView(props: WorkflowStudioViewProps) {
  return (
    <ReactFlowProvider>
      <StudioInner {...props} />
    </ReactFlowProvider>
  );
}
