import { resolveServiceIcon } from '../../data/seedData';
import type { ServiceConnectionStatus } from '../../types/api';
import { ServiceGlyph, StatusIcon } from '../../components/ui/Icons';

interface ServicesViewProps {
  services: ServiceConnectionStatus[];
  onToggleService: (service: ServiceConnectionStatus) => void;
}

export function ServicesView({ services, onToggleService }: ServicesViewProps) {
  return (
    <section aria-label="Services connectés">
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
                  <span className="meta-chip">Disponible</span>
                )}
              </div>

              <div>
                <h3 className="routine-title">{srv.display_name}</h3>
                <p className="routine-trigger" style={{ marginTop: 4 }}>
                  {srv.description ?? `Intégration ${srv.display_name}`}
                </p>
              </div>
            </div>

            <button
              type="button"
              className={`secondary-btn ${srv.connected ? 'is-neutral' : ''}`}
              onClick={() => onToggleService(srv)}
            >
              {srv.connected ? 'Déconnecter' : 'Connecter'}
            </button>
          </article>
        ))}
      </div>
    </section>
  );
}
