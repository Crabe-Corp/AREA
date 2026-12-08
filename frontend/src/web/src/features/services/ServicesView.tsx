import { ServiceGlyph, StatusIcon } from '../../components/ui/Icons';
import {
  formatServiceLabel,
  getServiceDescription,
  resolveServiceIcon,
} from '../../data/seedData';
import { useI18n } from '../../i18n';
import type { ServiceConnectionStatus } from '../../types/api';

interface ServicesViewProps {
  services: ServiceConnectionStatus[];
  onToggleService: (service: ServiceConnectionStatus) => void;
}

export function ServicesView({ services, onToggleService }: ServicesViewProps) {
  const { dict, locale } = useI18n();

  return (
    <section aria-label={dict.services.sectionAria}>
      <div className="cards-grid">
        {services.map((srv) => {
          const displayName = formatServiceLabel(srv.service, locale);
          const description = getServiceDescription(srv.service, locale);

          return (
            <article key={srv.service} className="catalog-card">
              <div className="catalog-card-top">
                <div className="catalog-header">
                  <div className="icon-badge">
                    <ServiceGlyph name={resolveServiceIcon(srv.service)} />
                  </div>
                  {srv.connected ? (
                    <span className="status-badge is-success">
                      <StatusIcon kind="success" />
                      <span>{dict.services.connectedBadge}</span>
                    </span>
                  ) : (
                    <span className="meta-chip">{dict.services.availableChip}</span>
                  )}
                </div>

                <div>
                  <h3 className="routine-title">{displayName}</h3>
                  <p className="routine-trigger" style={{ marginTop: 4 }}>
                    {description}
                  </p>
                </div>
              </div>

              <button
                type="button"
                className={`secondary-btn ${srv.connected ? 'is-neutral' : ''}`}
                onClick={() => onToggleService(srv)}
              >
                {srv.connected ? dict.services.disconnectBtn : dict.services.connectBtn}
              </button>
            </article>
          );
        })}
      </div>
    </section>
  );
}
