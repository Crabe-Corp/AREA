import { StatusBadge } from '../../components/ui/StatusBadge';
import { formatServiceLabel } from '../../data/seedData';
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
  const formattedServerTime = serverTime
    ? new Date(serverTime * 1000).toLocaleString('fr-FR')
    : 'Mode autonome local';

  return (
    <div className="page-stack">
      <section className="outlined-card" aria-labelledby="help-status-title">
        <div className="section-header-row">
          <div>
            <span className="builder-step-tag">Découverte de services · Contrat /about.json</span>
            <h2 id="help-status-title" className="section-title">
              État du serveur d&apos;application Solar
            </h2>
          </div>
          <StatusBadge status={syncMode !== 'offline' ? 'success' : 'running'} />
        </div>

        <div className="token-row" style={{ marginBottom: 16 }}>
          <span className="meta-chip">Mode : {syncMode}</span>
          <span className="meta-chip">Hôte client : {clientHost ?? '127.0.0.1'}</span>
          <span className="meta-chip">Horloge serveur : {formattedServerTime}</span>
          <span className="meta-chip">{catalog.length} services répertoriés</span>
          <span className="meta-chip">
            Scheduler hooks : {healthChecks?.hooks_scheduler ?? (syncMode === 'offline' ? 'local' : 'disabled')}
          </span>
        </div>

        <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12 }}>
          <button type="button" className="secondary-btn" onClick={onRefresh}>
            Rafraîchir /about.json
          </button>
          <button
            type="button"
            className="ghost-btn"
            onClick={() => onNavigate('settings')}
          >
            Configurer l&apos;URL du serveur API
          </button>
        </div>
      </section>

      <section className="cards-grid" aria-label="Guide de démarrage en 3 étapes">
        <article className="catalog-card">
          <div className="catalog-card-top">
            <span className="builder-step-tag">Étape 01</span>
            <h3 className="routine-title">Connecter tes services</h3>
            <p className="routine-trigger">
              Autorise GitHub, Google Workspace, Discord, Notion ou Jenkins via OAuth2 PKCE ou jeton
              dédié dans l&apos;onglet Services.
            </p>
          </div>
          <button
            type="button"
            className="ghost-btn"
            onClick={() => onNavigate('services')}
          >
            Ouvrir les Services
          </button>
        </article>

        <article className="catalog-card">
          <div className="catalog-card-top">
            <span className="builder-step-tag">Étape 02</span>
            <h3 className="routine-title">Filtrer avec une Condition IF</h3>
            <p className="routine-trigger">
              Choisis un événement déclencheur puis ajoute si besoin une condition typée (
              <code>eq</code>, <code>contains</code>, <code>exists</code>) sur les champs reçus.
            </p>
          </div>
          <button
            type="button"
            className="ghost-btn"
            onClick={() => onNavigate('explorer')}
          >
            Parcourir les modèles
          </button>
        </article>

        <article className="catalog-card">
          <div className="catalog-card-top">
            <span className="builder-step-tag">Étape 03</span>
            <h3 className="routine-title">Chaîner des REActions interpolées</h3>
            <p className="routine-trigger">
              Combine plusieurs réactions successives en injectant les variables sûres{' '}
              <code>{'{{ trigger.title }}'}</code> ou <code>{'{{ trigger.url }}'}</code>.
            </p>
          </div>
          <button type="button" className="primary-btn" onClick={onOpenBuilder}>
            Ouvrir le Constructeur
          </button>
        </article>
      </section>

      <article className="legal-article" aria-labelledby="help-catalog-title">
        <span className="builder-step-tag">Référentiel dynamique</span>
        <h2 id="help-catalog-title">
          Catalogue des Actions, Variables & REActions disponibles
        </h2>
        <div className="data-table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th scope="col">Service</th>
                <th scope="col">Déclencheurs (Actions)</th>
                <th scope="col">Variables interpolables</th>
                <th scope="col">Réactions disponibles</th>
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
                      <strong>{srv.displayName ?? formatServiceLabel(srv.name)}</strong>
                    </td>
                    <td>{srv.actions.map((a) => a.name).join(', ') || '—'}</td>
                    <td>
                      {fields.length > 0
                        ? fields.map((f) => `{{ trigger.${f} }}`).join(', ')
                        : 'Payload dynamique'}
                    </td>
                    <td>{srv.reactions.map((r) => r.name).join(', ') || '—'}</td>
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
