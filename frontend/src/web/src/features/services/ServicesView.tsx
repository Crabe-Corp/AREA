import { useState } from 'react';
import { ServiceGlyph, StatusIcon } from '../../components/ui/Icons';
import {
  formatServiceLabel,
  getServiceDescription,
  resolveServiceIcon,
} from '../../data/seedData';
import { useI18n } from '../../i18n';
import type { ServiceConnectionStatus } from '../../types/api';
import { ApiKeyConfigForm } from './ApiKeyConfigForm';
import { OAuthConfigForm } from './OAuthConfigForm';

interface ServicesViewProps {
  services: ServiceConnectionStatus[];
  onToggleService: (service: ServiceConnectionStatus) => Promise<void> | void;
  onRefreshServices?: () => Promise<void> | void;
}

export function ServicesView({
  services,
  onToggleService,
  onRefreshServices,
}: ServicesViewProps) {
  const { dict, fmt, locale } = useI18n();
  const [configuringOAuth, setConfiguringOAuth] = useState<string | null | undefined>(
    undefined,
  );
  const [configuringApiKey, setConfiguringApiKey] = useState<{
    service: string;
    displayName: string;
  } | null>(null);
  const [locallyConnected, setLocallyConnected] = useState<Record<string, boolean>>({});
  const [busyService, setBusyService] = useState<string | null>(null);
  const [serviceError, setServiceError] = useState<string | null>(null);

  async function handleToggle(srv: ServiceConnectionStatus, connected: boolean, displayName: string) {
    setServiceError(null);
    setBusyService(srv.service);
    try {
      await onToggleService({ ...srv, connected });
      if (connected) {
        setLocallyConnected((prev) => {
          const next = { ...prev };
          delete next[srv.service];
          return next;
        });
      }
    } catch (err) {
      setServiceError(
        err instanceof Error
          ? err.message
          : fmt(dict.services.oauthToggleFailed, { name: displayName }),
      );
    } finally {
      setBusyService(null);
    }
  }

  return (
    <section aria-label={dict.services.sectionAria}>
      <div
        style={{
          display: 'flex',
          justifyContent: 'flex-end',
          marginBottom: 16,
        }}
      >
        <button
          type="button"
          className="secondary-btn"
          onClick={() => {
            setConfiguringApiKey(null);
            setConfiguringOAuth(null);
          }}
        >
          {dict.services.addOAuthBtn}
        </button>
      </div>

      {serviceError && (
        <div role="alert" className="error-summary" style={{ marginBottom: 16 }}>
          {serviceError}
        </div>
      )}

      {configuringOAuth !== undefined && (
        <OAuthConfigForm
          key={configuringOAuth ?? '__new__'}
          serviceSlug={configuringOAuth}
          onClose={() => setConfiguringOAuth(undefined)}
          onSaved={() => {
            void onRefreshServices?.();
          }}
        />
      )}

      {configuringApiKey && (
        <ApiKeyConfigForm
          service={configuringApiKey.service}
          displayName={configuringApiKey.displayName}
          onClose={() => setConfiguringApiKey(null)}
          onConnected={(svc) => {
            setLocallyConnected((prev) => ({ ...prev, [svc]: true }));
            void onRefreshServices?.();
          }}
        />
      )}

      <div className="cards-grid">
        {services.map((srv) => {
          const displayName = formatServiceLabel(srv.service, locale);
          const description = getServiceDescription(srv.service, locale);
          const isOAuth = srv.auth_type === 'oauth2';
          const isApiKey = srv.auth_type === 'api_key';
          const connected = locallyConnected[srv.service] ?? srv.connected;

          return (
            <article key={srv.service} className="catalog-card">
              <div className="catalog-card-top">
                <div className="catalog-header">
                  <div className="icon-badge">
                    <ServiceGlyph name={resolveServiceIcon(srv.service)} />
                  </div>
                  {connected ? (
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

              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
                <button
                  type="button"
                  className={`secondary-btn ${connected ? 'is-neutral' : ''}`}
                  disabled={busyService === srv.service}
                  onClick={() => {
                    if (isApiKey && !connected) {
                      setServiceError(null);
                      setConfiguringOAuth(undefined);
                      setConfiguringApiKey({ service: srv.service, displayName });
                      return;
                    }
                    void handleToggle(srv, connected, displayName);
                  }}
                >
                  {connected ? dict.services.disconnectBtn : dict.services.connectBtn}
                </button>
                {isOAuth && (
                  <button
                    type="button"
                    className="ghost-btn"
                    onClick={() => {
                      setServiceError(null);
                      setConfiguringApiKey(null);
                      setConfiguringOAuth(srv.service);
                    }}
                  >
                    {dict.services.configureOAuthBtn}
                  </button>
                )}
                {isApiKey && (
                  <button
                    type="button"
                    className="ghost-btn"
                    onClick={() => {
                      setServiceError(null);
                      setConfiguringOAuth(undefined);
                      setConfiguringApiKey({ service: srv.service, displayName });
                    }}
                  >
                    {dict.services.apiKeysBtn}
                  </button>
                )}
              </div>
            </article>
          );
        })}
      </div>
    </section>
  );
}
