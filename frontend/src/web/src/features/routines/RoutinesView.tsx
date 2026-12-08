import { useState } from 'react';
import { ArrowRightIcon, PlusIcon, ServiceGlyph } from '../../components/ui/Icons';
import { StatusBadge } from '../../components/ui/StatusBadge';
import {
  collectWorkflowReactions,
  formatServiceLabel,
  resolveServiceIcon,
} from '../../data/seedData';
import {
  fetchWorkflowLogsRequest,
  preflightWorkflowRequest,
} from '../../lib/api/client';
import type {
  ExecutionLogResponse,
  PreflightReport,
  WorkflowResponse,
} from '../../types/api';

interface RoutinesViewProps {
  workflows: WorkflowResponse[];
  onToggleWorkflow: (workflow: WorkflowResponse) => void;
  onSimulateWorkflow: (workflow: WorkflowResponse) => Promise<void> | void;
  onExecuteWorkflow: (workflow: WorkflowResponse) => Promise<void>;
  onEditWorkflow: (workflow: WorkflowResponse) => void;
  onDeleteWorkflow: (workflowId: string) => void;
  onOpenBuilder: () => void;
}

const LOG_PAGE_SIZE = 5;

export function RoutinesView({
  workflows,
  onToggleWorkflow,
  onSimulateWorkflow,
  onExecuteWorkflow,
  onEditWorkflow,
  onDeleteWorkflow,
  onOpenBuilder,
}: RoutinesViewProps) {
  const [filter, setFilter] = useState<'all' | 'active' | 'paused'>('all');
  const [expandedId, setExpandedId] = useState<string | null>(null);
  const [routineLogs, setRoutineLogs] = useState<ExecutionLogResponse[]>([]);
  const [hasMoreLogs, setHasMoreLogs] = useState(false);
  const [loadingPanel, setLoadingPanel] = useState(false);
  const [preflight, setPreflight] = useState<PreflightReport | null>(null);
  const [busyAction, setBusyAction] = useState<string | null>(null);

  const activeCount = workflows.filter((wf) => wf.enabled).length;
  const filtered = workflows.filter((wf) => {
    if (filter === 'active') return wf.enabled;
    if (filter === 'paused') return !wf.enabled;
    return true;
  });

  async function loadLogsFor(wf: WorkflowResponse, beforeId?: number) {
    setLoadingPanel(true);
    try {
      const batch = await fetchWorkflowLogsRequest(wf, LOG_PAGE_SIZE, beforeId);
      setRoutineLogs((prev) => (beforeId ? [...prev, ...batch] : batch));
      setHasMoreLogs(batch.length === LOG_PAGE_SIZE);
    } finally {
      setLoadingPanel(false);
    }
  }

  async function toggleDetails(wf: WorkflowResponse) {
    if (expandedId === wf.id) {
      setExpandedId(null);
      setPreflight(null);
      return;
    }
    setExpandedId(wf.id);
    setPreflight(null);
    setRoutineLogs([]);
    await loadLogsFor(wf);
  }

  async function handleRunNow(wf: WorkflowResponse) {
    setBusyAction('execute');
    try {
      await onExecuteWorkflow(wf);
      await loadLogsFor(wf);
    } finally {
      setBusyAction(null);
    }
  }

  async function handleDryRun(wf: WorkflowResponse) {
    setBusyAction('dry-run');
    try {
      await onSimulateWorkflow(wf);
    } finally {
      setBusyAction(null);
    }
  }

  async function handlePreflight(wf: WorkflowResponse) {
    setBusyAction('preflight');
    try {
      const report = await preflightWorkflowRequest(wf.id, false);
      setPreflight(report);
    } finally {
      setBusyAction(null);
    }
  }

  return (
    <section aria-label="Toutes les routines">
      <div className="toolbar-row">
        <div className="filter-pills" role="group" aria-label="Filtrer par état">
          <button
            type="button"
            className={`filter-pill ${filter === 'all' ? 'is-active' : ''}`}
            onClick={() => setFilter('all')}
          >
            Toutes ({workflows.length})
          </button>
          <button
            type="button"
            className={`filter-pill ${filter === 'active' ? 'is-active' : ''}`}
            onClick={() => setFilter('active')}
          >
            Actives ({activeCount})
          </button>
          <button
            type="button"
            className={`filter-pill ${filter === 'paused' ? 'is-active' : ''}`}
            onClick={() => setFilter('paused')}
          >
            En pause ({workflows.length - activeCount})
          </button>
        </div>

        <button type="button" className="primary-btn" onClick={onOpenBuilder}>
          <PlusIcon />
          <span>Nouvelle routine</span>
        </button>
      </div>

      <div className="routines-stack">
        {filtered.map((wf) => {
          const isOpen = expandedId === wf.id;
          const lastLogId = routineLogs[routineLogs.length - 1]?.id;

          return (
            <div key={wf.id}>
              <article className="routine-card">
                <div className="routine-card-left">
                  <div className="icon-badge">
                    <ServiceGlyph name={resolveServiceIcon(wf.trigger.service)} />
                  </div>
                  <div className="routine-body">
                    <div className="routine-title-row">
                      <h3 className="routine-title">{wf.name}</h3>
                      {wf.condition && <span className="condition-chip">IF</span>}
                    </div>
                    <div className="routine-chain">
                      <span>
                        {formatServiceLabel(wf.trigger.service)} ({wf.trigger.action})
                      </span>
                      <span className="chain-arrow">
                        <ArrowRightIcon />
                      </span>
                      <span>
                        {collectWorkflowReactions(wf)
                          .map((r) => `${formatServiceLabel(r.service)} (${r.reaction})`)
                          .join(' → ')}
                      </span>
                    </div>
                  </div>
                </div>

                <div className="routine-controls">
                  <button
                    type="button"
                    className="ghost-btn"
                    onClick={() => onEditWorkflow(wf)}
                  >
                    Modifier
                  </button>
                  <button
                    type="button"
                    className="ghost-btn"
                    aria-expanded={isOpen}
                    onClick={() => void toggleDetails(wf)}
                  >
                    {isOpen ? 'Fermer' : 'Activité'}
                  </button>
                  <button
                    type="button"
                    className="ghost-btn"
                    aria-label={`Supprimer ${wf.name}`}
                    onClick={() => onDeleteWorkflow(wf.id)}
                  >
                    Supprimer
                  </button>
                  <button
                    type="button"
                    role="switch"
                    aria-checked={wf.enabled}
                    aria-label={`Activer ${wf.name}`}
                    className={`switch-btn ${wf.enabled ? 'is-on' : ''}`}
                    onClick={() => onToggleWorkflow(wf)}
                  >
                    <span className="switch-track">
                      <span className="switch-thumb" />
                    </span>
                  </button>
                </div>
              </article>

              {isOpen && (
                <div className="detail-panel" role="region" aria-label={`Détails ${wf.name}`}>
                  <div
                    style={{
                      display: 'flex',
                      flexWrap: 'wrap',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      gap: 10,
                      marginBottom: 14,
                    }}
                  >
                    <span className="builder-step-tag">Exécution & Journaux</span>
                    <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
                      <button
                        type="button"
                        className="secondary-btn"
                        style={{ minHeight: 36, padding: '6px 12px' }}
                        disabled={busyAction !== null}
                        onClick={() => void handleRunNow(wf)}
                      >
                        {busyAction === 'execute' ? 'Exécution...' : 'Exécuter'}
                      </button>
                      <button
                        type="button"
                        className="ghost-btn"
                        style={{ minHeight: 36, padding: '6px 12px' }}
                        disabled={busyAction !== null}
                        onClick={() => void handleDryRun(wf)}
                      >
                        {busyAction === 'dry-run' ? 'Simulation...' : 'Dry-run'}
                      </button>
                      <button
                        type="button"
                        className="ghost-btn"
                        style={{ minHeight: 36, padding: '6px 12px' }}
                        disabled={busyAction !== null}
                        onClick={() => void handlePreflight(wf)}
                      >
                        Diagnostic
                      </button>
                    </div>
                  </div>

                  {preflight && (
                    <div
                      className={preflight.ok ? 'notice-banner' : 'error-summary'}
                      style={{ marginBottom: 12 }}
                    >
                      {preflight.ok
                        ? 'Diagnostic pré-vol valide (structure, paramètres stricts et interpolations).'
                        : preflight.blocking_errors.map((e) => e.message).join(' · ')}
                    </div>
                  )}

                  {routineLogs.length === 0 && !loadingPanel ? (
                    <p className="form-hint">Aucune exécution enregistrée pour cette routine.</p>
                  ) : (
                    <div className="meanwhile-list">
                      {routineLogs.map((entry) => (
                        <div key={entry.id} className="meanwhile-item">
                          <div className="notif-item-row">
                            <StatusBadge status={entry.status} />
                            <span className="notif-item-time">
                              {entry.duration_ms !== null ? `${entry.duration_ms} ms · ` : ''}
                              {entry.executed_at}
                            </span>
                          </div>
                          <p className="meanwhile-event">
                            {entry.summary ?? entry.error_message ?? wf.name}
                          </p>
                          {entry.step_results.length > 0 && (
                            <div className="token-row">
                              {entry.step_results.map((step, idx) => (
                                <span
                                  key={`${entry.id}-${idx}`}
                                  className="meta-chip"
                                >
                                  {String(step.service ?? step.node_type ?? `étape ${idx + 1}`)} ·{' '}
                                  {String(step.status ?? 'ok')}
                                </span>
                              ))}
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  )}

                  {hasMoreLogs && lastLogId !== undefined && (
                    <div style={{ marginTop: 12 }}>
                      <button
                        type="button"
                        className="inline-link"
                        disabled={loadingPanel}
                        onClick={() => void loadLogsFor(wf, lastLogId)}
                      >
                        {loadingPanel ? 'Chargement...' : 'Afficher les exécutions plus anciennes'}
                      </button>
                    </div>
                  )}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </section>
  );
}
