import { useState } from 'react';
import {
  formatActionSummary,
  formatReactionSummary,
  resolveServiceIcon,
} from '../../data/seedData';
import type { ExecutionLogResponse, WorkflowResponse } from '../../types/api';
import { ArrowRightIcon, PlusIcon, ServiceGlyph } from '../../components/ui/Icons';
import { StatusBadge } from '../../components/ui/StatusBadge';

interface RoutinesViewProps {
  workflows: WorkflowResponse[];
  logs: ExecutionLogResponse[];
  selectedWorkflowId: string | null;
  onSelectWorkflow: (workflow: WorkflowResponse | null) => void;
  onToggleWorkflow: (workflow: WorkflowResponse) => void;
  onSimulateWorkflow: (workflow: WorkflowResponse) => void;
  onDeleteWorkflow: (workflowId: string) => void;
  onOpenBuilder: () => void;
}

export function RoutinesView({
  workflows,
  logs,
  selectedWorkflowId,
  onSelectWorkflow,
  onToggleWorkflow,
  onSimulateWorkflow,
  onDeleteWorkflow,
  onOpenBuilder,
}: RoutinesViewProps) {
  const [filter, setFilter] = useState<'all' | 'active' | 'paused'>('all');

  const activeCount = workflows.filter((wf) => wf.enabled).length;
  const filtered = workflows.filter((wf) => {
    if (filter === 'active') return wf.enabled;
    if (filter === 'paused') return !wf.enabled;
    return true;
  });

  return (
    <section aria-label="Toutes les routines">
      <div className="toolbar-row">
        <div className="filter-pills" role="group" aria-label="Filtrer par état">
          <button
            type="button"
            className={`filter-pill ${filter === 'all' ? 'is-active' : ''}`}
            aria-pressed={filter === 'all'}
            onClick={() => setFilter('all')}
          >
            Toutes ({workflows.length})
          </button>
          <button
            type="button"
            className={`filter-pill ${filter === 'active' ? 'is-active' : ''}`}
            aria-pressed={filter === 'active'}
            onClick={() => setFilter('active')}
          >
            Actives ({activeCount})
          </button>
          <button
            type="button"
            className={`filter-pill ${filter === 'paused' ? 'is-active' : ''}`}
            aria-pressed={filter === 'paused'}
            onClick={() => setFilter('paused')}
          >
            En pause ({workflows.length - activeCount})
          </button>
        </div>

        <button type="button" className="primary-btn" onClick={onOpenBuilder}>
          <PlusIcon />
          <span>Composer une routine</span>
        </button>
      </div>

      <div className="routines-stack">
        {filtered.map((wf) => {
          const isExpanded = selectedWorkflowId === wf.id;
          const workflowLogs = logs.filter((entry) => entry.area_id === wf.id);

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
                      <span className="meta-chip">
                        {wf.reactions.length} réaction{wf.reactions.length > 1 ? 's' : ''}
                      </span>
                      {wf.condition && (
                        <span className="condition-chip">
                          SI {wf.condition.field} {wf.condition.operator}{' '}
                          {String(wf.condition.value ?? '')}
                        </span>
                      )}
                    </div>
                    <p className="routine-trigger">
                      {formatActionSummary(wf.trigger.service, wf.trigger.action)}
                    </p>
                    <div className="routine-chain">
                      <span className="chain-arrow">
                        <ArrowRightIcon />
                      </span>
                      <span>
                        {wf.reactions
                          .map((r) => formatReactionSummary(r.service, r.reaction))
                          .join(' + ')}
                      </span>
                    </div>
                  </div>
                </div>

                <div className="routine-controls">
                  <button
                    type="button"
                    className="ghost-btn"
                    onClick={() => onSimulateWorkflow(wf)}
                  >
                    Simuler
                  </button>
                  <button
                    type="button"
                    className="ghost-btn"
                    aria-expanded={isExpanded}
                    onClick={() => onSelectWorkflow(isExpanded ? null : wf)}
                  >
                    {isExpanded ? 'Masquer' : 'Journal'}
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

              {isExpanded && (
                <div className="detail-panel" style={{ marginTop: 12 }}>
                  <div className="section-header-row">
                    <div>
                      <span className="builder-step-tag">Journal d&apos;exécution & Nœuds</span>
                      <h4 className="routine-title">{wf.description || wf.name}</h4>
                    </div>
                    <button
                      type="button"
                      className="ghost-btn"
                      onClick={() => onDeleteWorkflow(wf.id)}
                    >
                      Supprimer la routine
                    </button>
                  </div>

                  <div className="meanwhile-list">
                    {workflowLogs.length === 0 ? (
                      <p className="form-hint">
                        Aucune exécution enregistrée pour cette routine. Clique sur « Simuler » pour
                        tester le flux.
                      </p>
                    ) : (
                      workflowLogs.map((entry) => (
                        <div key={entry.id} className="meanwhile-item">
                          <div className="notif-item-row">
                            <StatusBadge status={entry.status} />
                            <span className="notif-item-time">
                              {entry.executed_at}
                              {entry.duration_ms ? ` · ${entry.duration_ms} ms` : ''}
                            </span>
                          </div>
                          <p className="meanwhile-event">
                            {entry.summary ?? `${entry.steps_count} étape(s) exécutée(s)`}
                          </p>
                        </div>
                      ))
                    )}
                  </div>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </section>
  );
}
