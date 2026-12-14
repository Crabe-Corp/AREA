import { useCallback, useEffect, useMemo, useState } from 'react';
import { ServiceGlyph, StatusIcon } from '../../components/ui/Icons';
import {
  formatServiceLabel,
  getServiceDescription,
  resolveServiceIcon,
} from '../../data/seedData';
import { useI18n } from '../../i18n';
import { deleteCredential, listCredentials, testCredential } from '../../lib/api/client';
import type { CredentialSummary, ServiceConnectionStatus } from '../../types/api';
import { CredentialModal, getCredentialDocsUrl } from './CredentialModal';
import { OAuthConfigForm } from './OAuthConfigForm';

interface ServicesViewProps {
  services: ServiceConnectionStatus[];
  onToggleService: (service: ServiceConnectionStatus) => Promise<void> | void;
  onRefreshServices?: () => Promise<void> | void;
}

type ActiveTab = 'connections' | 'catalog';

const AI_PROVIDER_LABELS: Record<string, string> = {
  gemini: 'Google Gemini',
  anthropic: 'Claude (Anthropic)',
  openai: 'ChatGPT (OpenAI)',
  openai_compatible: 'OpenAI-compatible',
};

function formatCredentialSubtitle(cred: CredentialSummary): string {
  const meta = cred.metadata ?? {};

  if (cred.service === 'ai') {
    const provider = AI_PROVIDER_LABELS[meta.provider ?? ''] ?? meta.provider ?? 'LLM';
    return meta.model ? `${provider} · ${meta.model}` : provider;
  }

  if (cred.service === 'jenkins') {
    const host = (meta.base_url ?? '').replace(/^https?:\/\//, '').replace(/\/+$/, '');
    if (meta.username && host) return `${meta.username} @ ${host}`;
    if (host) return host;
  }

  if (cred.service === 'discord') {
    const hasWebhook = cred.scopes.includes('webhook_url');
    const hasBot = cred.scopes.includes('bot_token');
    if (hasWebhook && hasBot) return 'Webhook + Bot Discord (ancien format)';
    if (hasWebhook) return 'Webhook Discord · envoi de messages';
    if (hasBot) return 'Bot Discord · écoute & actions';
  }

  if (cred.service === 'github') {
    if (cred.scopes.includes('access_token')) return 'Personal Access Token (PAT)';
    if (cred.scopes.length > 0) return `OAuth2 · scopes : ${cred.scopes.join(', ')}`;
    return 'OAuth2 GitHub';
  }

  const metaValues = Object.values(meta).filter(Boolean);
  if (metaValues.length > 0) return metaValues.join(' · ');
  return 'Connexion chiffrée';
}

function isBuiltInService(srv: ServiceConnectionStatus): boolean {
  return srv.service === 'timer' || srv.auth_type === 'none';
}

export function ServicesView({
  services,
  onToggleService,
  onRefreshServices,
}: ServicesViewProps) {
  const { dict, fmt, locale } = useI18n();
  const [activeTab, setActiveTab] = useState<ActiveTab>('connections');
  const [searchQuery, setSearchQuery] = useState('');
  const [showAdminPanel, setShowAdminPanel] = useState(false);
  const [configuringOAuth, setConfiguringOAuth] = useState<string | null | undefined>(undefined);
  const [busyService, setBusyService] = useState<string | null>(null);
  const [serviceError, setServiceError] = useState<string | null>(null);
  const [vaultCredentials, setVaultCredentials] = useState<CredentialSummary[]>([]);
  const [credModalState, setCredModalState] = useState<{
    open: boolean;
    lockedService?: string;
    editing?: CredentialSummary | null;
  }>({ open: false });
  const [testingCredId, setTestingCredId] = useState<string | null>(null);
  const [confirmDeleteId, setConfirmDeleteId] = useState<string | null>(null);
  const [testResults, setTestResults] = useState<Record<string, { valid: boolean; detail: string }>>(
    {},
  );

  const loadVault = useCallback(async () => {
    try {
      const items = await listCredentials();
      setVaultCredentials(items);
    } catch {
      // Keep UI resilient in demo/offline mode
    }
  }, []);

  useEffect(() => {
    void loadVault();
  }, [loadVault]);

  const countByService = useMemo(() => {
    const counts: Record<string, number> = {};
    for (const cred of vaultCredentials) {
      counts[cred.service] = (counts[cred.service] ?? 0) + 1;
    }
    return counts;
  }, [vaultCredentials]);

  const normalizedQuery = searchQuery.trim().toLowerCase();

  const filteredCredentials = useMemo(() => {
    if (!normalizedQuery) return vaultCredentials;
    return vaultCredentials.filter((cred) => {
      const serviceLabel = formatServiceLabel(cred.service, locale).toLowerCase();
      const subtitle = formatCredentialSubtitle(cred).toLowerCase();
      return (
        cred.label.toLowerCase().includes(normalizedQuery) ||
        cred.service.toLowerCase().includes(normalizedQuery) ||
        serviceLabel.includes(normalizedQuery) ||
        subtitle.includes(normalizedQuery)
      );
    });
  }, [vaultCredentials, normalizedQuery, locale]);

  const filteredServices = useMemo(() => {
    if (!normalizedQuery) return services;
    return services.filter((srv) => {
      const displayName = formatServiceLabel(srv.service, locale).toLowerCase();
      const description = getServiceDescription(srv.service, locale).toLowerCase();
      return (
        srv.service.toLowerCase().includes(normalizedQuery) ||
        displayName.includes(normalizedQuery) ||
        description.includes(normalizedQuery)
      );
    });
  }, [services, normalizedQuery, locale]);

  const oauthServices = useMemo(
    () => services.filter((srv) => srv.auth_type === 'oauth2'),
    [services],
  );

  async function handleTestCredential(cred: CredentialSummary) {
    setTestingCredId(cred.id);
    try {
      const res = await testCredential(cred.id);
      setTestResults((prev) => ({ ...prev, [cred.id]: res }));
    } catch (err) {
      setTestResults((prev) => ({
        ...prev,
        [cred.id]: { valid: false, detail: err instanceof Error ? err.message : 'Erreur test' },
      }));
    } finally {
      setTestingCredId(null);
    }
  }

  async function handleDeleteCredential(cred: CredentialSummary) {
    setServiceError(null);
    try {
      await deleteCredential(cred.id);
      setVaultCredentials((prev) => prev.filter((item) => item.id !== cred.id));
      setConfirmDeleteId(null);
      void onRefreshServices?.();
    } catch (err) {
      setServiceError(err instanceof Error ? err.message : 'Impossible de supprimer la connexion.');
    }
  }

  async function handleOAuthConnect(srv: ServiceConnectionStatus, displayName: string) {
    setServiceError(null);
    setBusyService(srv.service);
    try {
      await onToggleService({ ...srv, connected: false });
      void loadVault();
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
      <div className="connections-header">
        <div>
          <h2 className="routine-title" style={{ margin: 0, fontSize: 18 }}>
            Connexions & Services
          </h2>
          <p className="routine-trigger" style={{ margin: '4px 0 0' }}>
            Gère tes comptes connectés et sélectionne-les librement dans chaque nœud du Studio.
          </p>
        </div>
        <button
          type="button"
          className="primary-btn"
          onClick={() => setCredModalState({ open: true })}
        >
          + Nouvelle connexion
        </button>
      </div>

      <div className="connections-toolbar">
        <div className="connections-tabs" role="tablist" aria-label="Vue connexions">
          <button
            type="button"
            role="tab"
            aria-selected={activeTab === 'connections'}
            className={`connections-tab ${activeTab === 'connections' ? 'is-active' : ''}`}
            onClick={() => setActiveTab('connections')}
          >
            Mes connexions ({vaultCredentials.length})
          </button>
          <button
            type="button"
            role="tab"
            aria-selected={activeTab === 'catalog'}
            className={`connections-tab ${activeTab === 'catalog' ? 'is-active' : ''}`}
            onClick={() => setActiveTab('catalog')}
          >
            Catalogue des services ({services.length})
          </button>
        </div>

        <input
          type="search"
          className="connections-search"
          placeholder="Rechercher un compte ou un service…"
          aria-label="Rechercher un compte ou un service"
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
        />
      </div>

      {serviceError && (
        <div role="alert" className="error-summary" style={{ marginBottom: 16 }}>
          {serviceError}
        </div>
      )}

      {credModalState.open && (
        <CredentialModal
          lockedService={credModalState.lockedService}
          editing={credModalState.editing}
          onClose={() => setCredModalState({ open: false })}
          onSaved={() => {
            setCredModalState({ open: false });
            setActiveTab('connections');
            void loadVault();
            void onRefreshServices?.();
          }}
        />
      )}

      {activeTab === 'connections' ? (
        filteredCredentials.length > 0 ? (
          <div className="connection-list">
            {filteredCredentials.map((cred) => {
              const serviceLabel = formatServiceLabel(cred.service, locale);
              const subtitle = formatCredentialSubtitle(cred);
              const testResult = testResults[cred.id];
              const isConfirmingDelete = confirmDeleteId === cred.id;

              return (
                <article key={cred.id} className="connection-row">
                  <div className="connection-row-main">
                    <div className="icon-badge">
                      <ServiceGlyph name={resolveServiceIcon(cred.service)} />
                    </div>
                    <div>
                      <div className="connection-row-title">
                        <strong>{cred.label}</strong>
                        <span className="meta-chip">{serviceLabel}</span>
                        <span className="status-badge is-success" style={{ fontSize: 11 }}>
                          <StatusIcon kind="success" />
                          <span>Actif</span>
                        </span>
                      </div>
                      <p className="connection-row-subtitle">{subtitle}</p>
                      {testResult && (
                        <p
                          className={`status-badge ${testResult.valid ? 'is-success' : 'is-error'}`}
                          style={{ margin: '8px 0 0', fontSize: 11, display: 'inline-flex' }}
                        >
                          {testResult.valid ? '✓ ' : '✗ '}
                          {testResult.detail}
                        </p>
                      )}
                    </div>
                  </div>

                  <div className="connection-row-actions">
                    <button
                      type="button"
                      className="ghost-btn"
                      disabled={testingCredId === cred.id}
                      onClick={() => void handleTestCredential(cred)}
                    >
                      {testingCredId === cred.id ? 'Test…' : 'Tester'}
                    </button>
                    <button
                      type="button"
                      className="secondary-btn"
                      onClick={() =>
                        setCredModalState({
                          open: true,
                          lockedService: cred.service,
                          editing: cred,
                        })
                      }
                    >
                      Modifier
                    </button>
                    {isConfirmingDelete ? (
                      <>
                        <button
                          type="button"
                          className="secondary-btn"
                          style={{ color: 'var(--color-error, #f87171)' }}
                          onClick={() => void handleDeleteCredential(cred)}
                        >
                          Confirmer
                        </button>
                        <button
                          type="button"
                          className="ghost-btn"
                          onClick={() => setConfirmDeleteId(null)}
                        >
                          Annuler
                        </button>
                      </>
                    ) : (
                      <button
                        type="button"
                        className="ghost-btn"
                        onClick={() => setConfirmDeleteId(cred.id)}
                      >
                        Supprimer
                      </button>
                    )}
                  </div>
                </article>
              );
            })}
          </div>
        ) : (
          <div className="connections-empty">
            <h3 className="routine-title" style={{ margin: '0 0 6px' }}>
              {normalizedQuery
                ? 'Aucune connexion ne correspond à ta recherche'
                : 'Aucune connexion configurée'}
            </h3>
            <p className="routine-trigger" style={{ margin: '0 0 18px' }}>
              {normalizedQuery
                ? 'Essaie un autre mot-clé ou parcours le catalogue des services.'
                : 'Ajoute ton premier compte (Discord, Jenkins, GitHub, AI…) pour l’utiliser dans tes routines.'}
            </p>
            <div style={{ display: 'inline-flex', gap: 10, flexWrap: 'wrap', justifyContent: 'center' }}>
              <button
                type="button"
                className="primary-btn"
                onClick={() => setCredModalState({ open: true })}
              >
                + Nouvelle connexion
              </button>
              <button
                type="button"
                className="secondary-btn"
                onClick={() => {
                  setSearchQuery('');
                  setActiveTab('catalog');
                }}
              >
                Voir le catalogue
              </button>
            </div>
          </div>
        )
      ) : (
        <div className="cards-grid">
          {filteredServices.map((srv) => {
            const displayName = formatServiceLabel(srv.service, locale);
            const description = getServiceDescription(srv.service, locale);
            const builtIn = isBuiltInService(srv);
            const isOAuth = srv.auth_type === 'oauth2';
            const accountCount = countByService[srv.service] ?? (srv.connected ? 1 : 0);

            return (
              <article key={srv.service} className="catalog-card">
                <div className="catalog-card-top">
                  <div className="catalog-header">
                    <div className="icon-badge">
                      <ServiceGlyph name={resolveServiceIcon(srv.service)} />
                    </div>
                    {builtIn ? (
                      <span className="meta-chip">Intégré</span>
                    ) : accountCount > 0 ? (
                      <span className="status-badge is-success">
                        <StatusIcon kind="success" />
                        <span>
                          {accountCount > 1 ? `${accountCount} comptes` : '1 compte'}
                        </span>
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

                {builtIn ? (
                  <p className="connection-row-subtitle" style={{ margin: 0 }}>
                    Aucune connexion requise · prêt dans le Studio
                  </p>
                ) : srv.service === 'github' ? (
                  <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 8 }}>
                    <button
                      type="button"
                      className="secondary-btn"
                      onClick={() =>
                        setCredModalState({ open: true, lockedService: 'github' })
                      }
                    >
                      {accountCount > 0 ? '+ Ajouter un PAT' : 'Connecter (PAT)'}
                    </button>
                    <button
                      type="button"
                      className="ghost-btn"
                      disabled={busyService === srv.service}
                      onClick={() => void handleOAuthConnect(srv, displayName)}
                    >
                      {busyService === srv.service ? 'Connexion…' : 'OAuth2'}
                    </button>
                    <a
                      href={getCredentialDocsUrl(srv.service)}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="connections-admin-link"
                      style={{ marginLeft: 'auto' }}
                    >
                      Guide ↗
                    </a>
                  </div>
                ) : isOAuth ? (
                  <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 8 }}>
                    <button
                      type="button"
                      className="secondary-btn"
                      disabled={busyService === srv.service}
                      onClick={() => void handleOAuthConnect(srv, displayName)}
                    >
                      {busyService === srv.service
                        ? 'Connexion…'
                        : accountCount > 0
                          ? 'Reconnecter OAuth'
                          : 'Connecter'}
                    </button>
                    <button
                      type="button"
                      className="ghost-btn"
                      onClick={() =>
                        setCredModalState({ open: true, lockedService: srv.service })
                      }
                    >
                      + Token / Clé
                    </button>
                    <a
                      href={getCredentialDocsUrl(srv.service)}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="connections-admin-link"
                      style={{ marginLeft: 'auto' }}
                    >
                      Guide ↗
                    </a>
                  </div>
                ) : (
                  <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 8 }}>
                    <button
                      type="button"
                      className="secondary-btn"
                      onClick={() =>
                        setCredModalState({ open: true, lockedService: srv.service })
                      }
                    >
                      {srv.service === 'discord'
                        ? '+ Webhook ou Bot'
                        : accountCount > 0
                          ? '+ Ajouter un compte'
                          : 'Connecter'}
                    </button>
                    <a
                      href={getCredentialDocsUrl(srv.service)}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="connections-admin-link"
                      style={{ marginLeft: 'auto' }}
                    >
                      Guide ↗
                    </a>
                  </div>
                )}
              </article>
            );
          })}
        </div>
      )}

      <div className="connections-footer">
        <span>🔒 Tous les secrets sont chiffrés AES-256-GCM en base et ne sont jamais renvoyés en clair.</span>
        <button
          type="button"
          className="connections-admin-link"
          aria-expanded={showAdminPanel}
          onClick={() => {
            setShowAdminPanel((prev) => {
              if (prev) setConfiguringOAuth(undefined);
              return !prev;
            });
          }}
        >
          ⚙ Paramètres OAuth2 avancés (Admin)
        </button>
      </div>

      {showAdminPanel && (
        <div className="connections-admin-panel">
          <div
            style={{
              display: 'flex',
              justifyContent: 'space-between',
              alignItems: 'center',
              flexWrap: 'wrap',
              gap: 12,
              marginBottom: configuringOAuth !== undefined ? 16 : 0,
            }}
          >
            <div>
              <strong style={{ fontSize: 14 }}>Applications OAuth2 (Admin)</strong>
              <p className="connection-row-subtitle" style={{ margin: '2px 0 0' }}>
                Configure le Client ID / Secret des fournisseurs OAuth2 de ton instance.
              </p>
            </div>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
              {oauthServices.map((srv) => (
                <button
                  key={srv.service}
                  type="button"
                  className="ghost-btn"
                  onClick={() => setConfiguringOAuth(srv.service)}
                >
                  Configurer {formatServiceLabel(srv.service, locale)}
                </button>
              ))}
              <button
                type="button"
                className="secondary-btn"
                onClick={() => setConfiguringOAuth(null)}
              >
                {dict.services.addOAuthBtn}
              </button>
            </div>
          </div>

          {configuringOAuth !== undefined && (
            <OAuthConfigForm
              key={configuringOAuth ?? '__new__'}
              serviceSlug={configuringOAuth}
              onClose={() => setConfiguringOAuth(undefined)}
              onSaved={() => {
                setConfiguringOAuth(undefined);
                void onRefreshServices?.();
              }}
            />
          )}
        </div>
      )}
    </section>
  );
}
