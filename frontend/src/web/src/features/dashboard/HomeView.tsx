import {
  formatActionSummary,
  formatReactionSummary,
  resolveServiceIcon,
} from '../../data/seedData';
import type { ExecutionLogResponse, WorkflowResponse } from '../../types/api';
import { ArrowRightIcon, PlusIcon, ServiceGlyph } from '../../components/ui/Icons';
import { StatusBadge } from '../../components/ui/StatusBadge';

interface HomeViewProps {
  workflows: WorkflowResponse[];
  logs: ExecutionLogResponse[];
  activeCount: number;
  selectedWorkflowId: string | null;
  onSelectWorkflow: (workflow: WorkflowResponse | null) => void;
  onToggleWorkflow: (workflow: WorkflowResponse) => void;
  onOpenBuilder: () => void;
}

export function HomeView({
  workflows,
  logs,
  activeCount,
  selectedWorkflowId,
  onSelectWorkflow,
  onToggleWorkflow,
  onOpenBuilder,
}: HomeViewProps) {
  const homeWorkflows = workflows.filter((wf) => wf.pinnedHome || wf.enabled);
  const selectedWorkflow = workflows.find((wf) => wf.id === selectedWorkflowId) ?? null;
  const activeBadgeLabel = `${activeCount} active${activeCount > 1 ? 's' : ''}`;

  return (
    <>
      <section className="cta-banner" aria-label="Création rapide">
        <div>
          <h2 className="cta-title">Et si ça se faisait tout seul ?</h2>
          <p className="cta-subtitle">
            Relie un déclencheur, une condition optionnelle et plusieurs réactions interpolées.
          </p>
        </div>
        <button type="button" className="primary-btn" onClick={onOpenBuilder}>
          <PlusIcon />
          <span>Composer une routine</span>
        </button>
      </section>

      <div className="home-grid">
        <section aria-label="Aperçu des routines">
          <div className="section-header-row">
            <h2 className="section-title">Mes routines</h2>
            <span className="status-badge is-primary">{activeBadgeLabel}</span>
          </div>

          <div className="routines-stack">
            {homeWorkflows.map((wf) => {
              const isSelected = wf.id === selectedWorkflowId;
              return (
                <article key={wf.id} className="routine-card">
                  <div className="routine-card-left">
                    <div className="icon-badge">
                      <ServiceGlyph name={resolveServiceIcon(wf.trigger.service)} />
                    </div>
                    <div className="routine-body">
                      <div className="routine-title-row">
                        <h3 className="routine-title">{wf.name}</h3>
                        {wf.condition && (
                          <span className="condition-chip">
                            SI {wf.condition.field} {wf.condition.operator}{' '}
                            {wf.condition.value !== undefined ? String(wf.condition.value) : ''}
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
                      aria-expanded={isSelected}
                      onClick={() => onSelectWorkflow(isSelected ? null : wf)}
                    >
                      {isSelected ? 'Fermer' : 'Inspecter'}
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
              );
            })}
          </div>

          {selectedWorkflow && (
            <section
              className="detail-panel"
              aria-label={`Détail instrumental de ${selectedWorkflow.name}`}
            >
              <div className="section-header-row">
                <div>
                  <span className="builder-step-tag">Inspection Orbitale · Contrat AREA</span>
                  <h3 className="section-title">{selectedWorkflow.name}</h3>
                </div>
                <button
                  type="button"
                  className="ghost-btn"
                  onClick={() => onSelectWorkflow(null)}
                >
                  Replier
                </button>
              </div>
              <p className="routine-trigger">{selectedWorkflow.description}</p>
              <div className="token-row">
                <span className="meta-chip">
                  Trigger : {selectedWorkflow.trigger.service}.{selectedWorkflow.trigger.action}
                </span>
                {selectedWorkflow.condition && (
                  <span className="meta-chip">
                    Condition : {selectedWorkflow.condition.field}{' '}
                    {selectedWorkflow.condition.operator}{' '}
                    {String(selectedWorkflow.condition.value ?? '')}
                  </span>
                )}
                {selectedWorkflow.reactions.map((reaction, idx) => (
                  <span key={`${reaction.service}-${idx}`} className="meta-chip">
                    Réaction #{idx + 1} : {reaction.service}.{reaction.reaction}
                  </span>
                ))}
              </div>
            </section>
          )}
        </section>

        <aside className="outlined-card" aria-label="Activité récente">
          <div className="section-header-row" style={{ marginBottom: 0 }}>
            <h2 className="section-title">Pendant ce temps...</h2>
          </div>
          <div className="meanwhile-list">
            {logs.slice(0, 4).map((log) => (
              <div key={log.id} className="meanwhile-item">
                <div className="notif-item-row">
                  <StatusBadge status={log.status} />
                  <span className="notif-item-time">{log.executed_at}</span>
                </div>
                <p className="meanwhile-event">
                  {log.summary ?? log.area_name ?? 'Exécution AREA'}
                </p>
                {log.error_message && (
                  <p className="form-hint" style={{ color: 'var(--color-error)' }}>
                    {log.error_message}
                  </p>
                )}
              </div>
            ))}
          </div>
        </aside>
      </div>
    </>
  );
}
