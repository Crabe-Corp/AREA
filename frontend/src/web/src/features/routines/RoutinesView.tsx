import { useState } from 'react';
import {
  collectWorkflowReactions,
  formatServiceLabel,
  resolveServiceIcon,
} from '../../data/seedData';
import type { WorkflowResponse } from '../../types/api';
import { ArrowRightIcon, PlusIcon, ServiceGlyph } from '../../components/ui/Icons';

interface RoutinesViewProps {
  workflows: WorkflowResponse[];
  onToggleWorkflow: (workflow: WorkflowResponse) => void;
  onSimulateWorkflow: (workflow: WorkflowResponse) => void;
  onEditWorkflow: (workflow: WorkflowResponse) => void;
  onDeleteWorkflow: (workflowId: string) => void;
  onOpenBuilder: () => void;
}

export function RoutinesView({
  workflows,
  onToggleWorkflow,
  onSimulateWorkflow,
  onEditWorkflow,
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
        {filtered.map((wf) => (
          <article key={wf.id} className="routine-card">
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
                onClick={() => onSimulateWorkflow(wf)}
              >
                Tester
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
        ))}
      </div>
    </section>
  );
}
