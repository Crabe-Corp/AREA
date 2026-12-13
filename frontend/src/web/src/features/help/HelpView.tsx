import { StatusBadge } from '../../components/ui/StatusBadge';
import { formatServiceLabel } from '../../data/seedData';
import { useI18n } from '../../i18n';
import type { AppRoute, BackendSyncMode, ServiceItem } from '../../types/api';

interface HelpViewProps {
  catalog: ServiceItem[];
  syncMode: BackendSyncMode;
  serverTime: number | null;
  clientHost: string | null;
  healthChecks?: Record<string, string> | null;
  onRefresh: () => Promise<void>;
  onOpenBuilder: () => void;
  onNavigate: (route: AppRoute) => void;
}

export function HelpView({
  catalog,
  syncMode,
  serverTime,
  clientHost,
  healthChecks,
  onRefresh,
  onOpenBuilder,
  onNavigate,
}: HelpViewProps) {
  const { dict, locale, fmt } = useI18n();
  const formattedServerTime = serverTime
    ? new Date(serverTime * 1000).toLocaleString(locale === 'en' ? 'en-US' : 'fr-FR')
    : dict.help.autonomousClock;

  const schedulerStatus =
    healthChecks?.hooks_scheduler ??
    (syncMode === 'offline' ? dict.help.schedulerLocal : dict.help.schedulerDisabled);

  return (
    <div className="page-stack">
      <section className="outlined-card" aria-labelledby="help-status-title">
        <div className="section-header-row">
          <div>
            <span className="builder-step-tag">{dict.help.statusTag}</span>
            <h2 id="help-status-title" className="section-title">
              {dict.help.statusTitle}
            </h2>
          </div>
          <StatusBadge status={syncMode !== 'offline' ? 'success' : 'running'} />
        </div>

        <div className="token-row" style={{ marginBottom: 16 }}>
          <span className="meta-chip">
            {fmt(dict.help.modeChip, { mode: syncMode })}
          </span>
          <span className="meta-chip">
            {fmt(dict.help.hostChip, { host: clientHost ?? dict.help.defaultHost })}
          </span>
          <span className="meta-chip">
            {fmt(dict.help.clockChip, { time: formattedServerTime })}
          </span>
          <span className="meta-chip">
            {fmt(dict.help.servicesCountChip, { count: catalog.length })}
          </span>
          <span className="meta-chip">
            {fmt(dict.help.schedulerChip, { status: schedulerStatus })}
          </span>
        </div>

        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12 }}>
          <button type="button" className="secondary-btn" onClick={() => void onRefresh()}>
            {dict.help.refreshBtn}
          </button>
          <button
            type="button"
            className="ghost-btn"
            onClick={() => onNavigate('settings')}
          >
            {dict.help.configureUrlBtn}
          </button>
        </div>
      </section>

      <section className="cards-grid" aria-label={dict.help.guideAria}>
        <article className="catalog-card">
          <div className="catalog-card-top">
            <span className="builder-step-tag">{dict.help.steps.oneTag}</span>
            <h3 className="routine-title">{dict.help.steps.oneTitle}</h3>
            <p className="routine-trigger">{dict.help.steps.oneText}</p>
          </div>
          <button
            type="button"
            className="ghost-btn"
            onClick={() => onNavigate('services')}
          >
            {dict.help.steps.oneBtn}
          </button>
        </article>

        <article className="catalog-card">
          <div className="catalog-card-top">
            <span className="builder-step-tag">{dict.help.steps.twoTag}</span>
            <h3 className="routine-title">{dict.help.steps.twoTitle}</h3>
            <p className="routine-trigger">{dict.help.steps.twoText}</p>
          </div>
          <button
            type="button"
            className="ghost-btn"
            onClick={() => onNavigate('explorer')}
          >
            {dict.help.steps.twoBtn}
          </button>
        </article>

        <article className="catalog-card">
          <div className="catalog-card-top">
            <span className="builder-step-tag">{dict.help.steps.threeTag}</span>
            <h3 className="routine-title">{dict.help.steps.threeTitle}</h3>
            <p className="routine-trigger">{dict.help.steps.threeText}</p>
          </div>
          <button type="button" className="primary-btn" onClick={onOpenBuilder}>
            {dict.help.steps.threeBtn}
          </button>
        </article>
      </section>

      <article className="legal-article" aria-labelledby="help-catalog-title">
        <span className="builder-step-tag">{dict.help.catalogTag}</span>
        <h2 id="help-catalog-title">{dict.help.catalogTitle}</h2>
        <div className="data-table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th scope="col">{dict.help.table.service}</th>
                <th scope="col">{dict.help.table.actions}</th>
                <th scope="col">{dict.help.table.variables}</th>
                <th scope="col">{dict.help.table.reactions}</th>
              </tr>
            </thead>
            <tbody>
              {catalog.map((srv) => {
                const fields = Array.from(
                  new Set(srv.actions.flatMap((a) => a.outputFields ?? [])),
                );
                return (
                  <tr key={srv.name}>
                    <td>
                      <strong>{srv.displayName ?? formatServiceLabel(srv.name, locale)}</strong>
                    </td>
                    <td>
                      {srv.actions.map((a) => a.name).join(', ') || dict.common.emptyDash}
                    </td>
                    <td>
                      {fields.length > 0
                        ? fields.map((f) => `{{ trigger.${f} }}`).join(', ')
                        : dict.help.table.dynamicPayload}
                    </td>
                    <td>
                      {srv.reactions.map((r) => r.name).join(', ') || dict.common.emptyDash}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </article>
    </div>
  );
}
