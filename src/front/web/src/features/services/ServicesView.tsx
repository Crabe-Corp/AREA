import { resolveServiceIcon } from '../../data/seedData';
import type { ServiceConnectionStatus } from '../../types/api';
import { ServiceGlyph, StatusIcon } from '../../components/ui/Icons';

interface ServicesViewProps {
  services: ServiceConnectionStatus[];
  onToggleService: (service: ServiceConnectionStatus) => void;
}

export function ServicesView({ services, onToggleService }: ServicesViewProps) {
  return (
    <section aria-label="Services et connecteurs OAuth2">
      <div className="cards-grid">
        {services.map((srv) => (
          <article key={srv.service} className="catalog-card">
            <div className="catalog-card-top">
              <div className="catalog-header">
                <div className="icon-badge">
                  <ServiceGlyph name={resolveServiceIcon(srv.service)} />
                </div>
                {srv.connected ? (
                  <span className="status-badge is-success">
                    <StatusIcon kind="success" />
                    <span>Connecté</span>
                  </span>
                ) : (
                  <span className="meta-chip">Disponible · {srv.auth_type.toUpperCase()}</span>
                )}
              </div>

              <div>
                <h3 className="routine-title">{srv.display_name}</h3>
                <p className="routine-trigger">
                  {srv.description ?? `Connecteur ${srv.display_name} (${srv.auth_type})`}
                </p>
                <p className="form-hint">
                  Compte : {srv.account_hint ?? (srv.connected ? 'Connecté' : 'Non connecté')}
                </p>
                {srv.scopes.length > 0 && (
                  <div className="token-row">
                    {srv.scopes.map((scope) => (
                      <span key={scope} className="meta-chip">
                        {scope.trim()}
                      </span>
                    ))}
                  </div>
                )}
              </div>
            </div>

            <button
              type="button"
              className={`secondary-btn ${srv.connected ? 'is-neutral' : ''}`}
              onClick={() => onToggleService(srv)}
            >
              {srv.connected ? 'Révoquer la connexion' : 'Connecter via OAuth2 / Clé'}
            </button>
          </article>
        ))}
      </div>
    </section>
  );
}
