import {
  collectWorkflowReactions,
  formatServiceLabel,
  resolveServiceIcon,
} from '../../data/seedData';
import type { ExecutionLogResponse, WorkflowResponse } from '../../types/api';
import { ArrowRightIcon, PlusIcon, ServiceGlyph } from '../../components/ui/Icons';
import { StatusBadge } from '../../components/ui/StatusBadge';

interface HomeViewProps {
  workflows: WorkflowResponse[];
  logs: ExecutionLogResponse[];
  activeCount: number;
  onToggleWorkflow: (workflow: WorkflowResponse) => void;
  onOpenBuilder: () => void;
}

export function HomeView({
  workflows,
  logs,
  activeCount,
  onToggleWorkflow,
  onOpenBuilder,
}: HomeViewProps) {
  const homeWorkflows = workflows.filter((wf) => wf.pinnedHome || wf.enabled);

  return (
    <>
      <section className="cta-banner" aria-label="Création rapide">
        <div>
          <h2 className="cta-title">Et si ça se faisait tout seul ?</h2>
          <p className="cta-subtitle">
            Assemble un déclencheur et des réactions sur le canevas visuel.
          </p>
        </div>
        <button type="button" className="primary-btn" onClick={onOpenBuilder}>
          <PlusIcon />
          <span>Nouvelle routine</span>
        </button>
      </section>

      <div className="home-grid">
        <section aria-label="Routines actives">
          <div className="section-header-row">
            <h2 className="section-title">Mes routines</h2>
            <span className="status-badge is-primary">
              {activeCount} active{activeCount > 1 ? 's' : ''}
            </span>
          </div>

          <div className="routines-stack">
            {homeWorkflows.map((wf) => (
              <article key={wf.id} className="routine-card">
                <div className="routine-card-left">
                  <div className="icon-badge">
                    <ServiceGlyph name={resolveServiceIcon(wf.trigger.service)} />
                  </div>
                  <div className="routine-body">
                    <h3 className="routine-title">{wf.name}</h3>
                    <div className="routine-chain">
                      <span>{formatServiceLabel(wf.trigger.service)}</span>
                      <span className="chain-arrow">
                        <ArrowRightIcon />
                      </span>
                      <span>
                        {collectWorkflowReactions(wf)
                          .map((r) => formatServiceLabel(r.service))
                          .join(', ')}
                      </span>
                    </div>
                  </div>
                </div>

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
              </article>
            ))}
          </div>
        </section>

        <aside className="outlined-card" aria-label="Activité récente">
          <div className="section-header-row">
            <h2 className="section-title">Pendant ce temps...</h2>
          </div>
          <div className="meanwhile-list">
            {logs.slice(0, 3).map((log) => (
              <div key={log.id} className="meanwhile-item">
                <div className="notif-item-row">
                  <StatusBadge status={log.status} />
                  <span className="notif-item-time">{log.executed_at}</span>
                </div>
                <p className="meanwhile-event">
                  {log.summary ?? log.area_name ?? 'Exécution'}
                </p>
              </div>
            ))}
          </div>
        </aside>
      </div>
    </>
  );
}
