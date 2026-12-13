import { ArrowRightIcon, PlusIcon, ServiceGlyph } from '../../components/ui/Icons';
import { StatusBadge } from '../../components/ui/StatusBadge';
import {
  collectWorkflowReactions,
  formatServiceLabel,
  resolveServiceIcon,
} from '../../data/seedData';
import { useI18n } from '../../i18n';
import type { ExecutionLogResponse, WorkflowResponse } from '../../types/api';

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
  const { dict, locale, fmt } = useI18n();
  const homeWorkflows = workflows.filter((wf) => wf.pinnedHome || wf.enabled);
  const activeTemplate =
    activeCount > 1 ? dict.home.activeCountPlural : dict.home.activeCountSingle;

  return (
    <>
      <section className="cta-banner" aria-label={dict.home.quickCreateAria}>
        <div>
          <h2 className="cta-title">{dict.home.ctaTitle}</h2>
          <p className="cta-subtitle">{dict.home.ctaSubtitle}</p>
        </div>
        <button type="button" className="primary-btn" onClick={onOpenBuilder}>
          <PlusIcon />
          <span>{dict.home.newRoutineBtn}</span>
        </button>
      </section>

      <div className="home-grid">
        <section aria-label={dict.home.activeRoutinesAria}>
          <div className="section-header-row">
            <h2 className="section-title">{dict.home.myRoutinesTitle}</h2>
            <span className="status-badge is-primary">
              {fmt(activeTemplate, { count: activeCount })}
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
                      <span>{formatServiceLabel(wf.trigger.service, locale)}</span>
                      <span className="chain-arrow">
                        <ArrowRightIcon />
                      </span>
                      <span>
                        {collectWorkflowReactions(wf)
                          .map((r) => formatServiceLabel(r.service, locale))
                          .join(', ')}
                      </span>
                    </div>
                  </div>
                </div>

                <button
                  type="button"
                  role="switch"
                  aria-checked={wf.enabled}
                  aria-label={fmt(dict.home.toggleWorkflowAria, { name: wf.name })}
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

        <aside className="outlined-card" aria-label={dict.home.recentActivityAria}>
          <div className="section-header-row">
            <h2 className="section-title">{dict.home.meanwhileTitle}</h2>
          </div>
          <div className="meanwhile-list">
            {logs.slice(0, 3).map((log) => (
              <div key={log.id} className="meanwhile-item">
                <div className="notif-item-row">
                  <StatusBadge status={log.status} />
                  <span className="notif-item-time">{log.executed_at}</span>
                </div>
                <p className="meanwhile-event">
                  {log.summary ?? log.area_name ?? dict.home.defaultExecution}
                </p>
              </div>
            ))}
          </div>
        </aside>
      </div>
    </>
  );
}
