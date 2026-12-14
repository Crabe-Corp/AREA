import { useCallback, useEffect, useMemo, useState } from 'react';
import { BrandLogo } from '../../components/ui/BrandLogo';
import { formatServiceLabel } from '../../data/seedData';
import { useI18n, type LocaleCode } from '../../i18n';
import { deleteCredential, listCredentials, testCredential } from '../../lib/api/client';
import type { CredentialSummary, ServiceConnectionStatus } from '../../types/api';
import { API_CREDENTIAL_TYPES, CredentialModal, detectType } from './CredentialModal';

interface ServicesViewProps {
  services: ServiceConnectionStatus[];
  onToggleService: (service: ServiceConnectionStatus) => Promise<void> | void;
  onRefreshServices?: () => Promise<void> | void;
}

type SortKey = 'updated' | 'created' | 'name';

function relativeTime(iso: string, locale: LocaleCode): string {
  const diffSec = Math.round((new Date(iso).getTime() - Date.now()) / 1000);
  const units: [Intl.RelativeTimeFormatUnit, number][] = [
    ['year', 31536000],
    ['month', 2592000],
    ['day', 86400],
    ['hour', 3600],
    ['minute', 60],
  ];
  const rtf = new Intl.RelativeTimeFormat(locale, { numeric: 'auto' });
  for (const [unit, secs] of units) {
    if (Math.abs(diffSec) >= secs) return rtf.format(Math.round(diffSec / secs), unit);
  }
  return rtf.format(0, 'minute');
}

export function ServicesView({
  services,
  onToggleService,
  onRefreshServices,
}: ServicesViewProps) {
  const { dict, fmt, locale } = useI18n();
  const [searchQuery, setSearchQuery] = useState('');
  const [sortBy, setSortBy] = useState<SortKey>('updated');
  const [serviceError, setServiceError] = useState<string | null>(null);
  const [vaultCredentials, setVaultCredentials] = useState<CredentialSummary[]>([]);
  const [modal, setModal] = useState<{ open: boolean; editing?: CredentialSummary }>({ open: false });
  const [menuId, setMenuId] = useState<string | null>(null);
  const [testingCredId, setTestingCredId] = useState<string | null>(null);
  const [confirmDeleteId, setConfirmDeleteId] = useState<string | null>(null);
  const [testResults, setTestResults] = useState<Record<string, { valid: boolean; detail: string }>>(
    {},
  );

  const loadVault = useCallback(async () => {
    try {
      setVaultCredentials(await listCredentials());
    } catch {
      // Keep UI resilient in demo/offline mode
    }
  }, []);

  useEffect(() => {
    void loadVault();
  }, [loadVault]);

  // Close the "⋮" menu on any outside click.
  useEffect(() => {
    if (!menuId) return;
    const close = () => {
      setMenuId(null);
      setConfirmDeleteId(null);
    };
    window.addEventListener('click', close);
    return () => window.removeEventListener('click', close);
  }, [menuId]);

  const oauthServices = useMemo(
    () => services.filter((srv) => srv.auth_type === 'oauth2').map((srv) => srv.service),
    [services],
  );

  const visibleCredentials = useMemo(() => {
    const q = searchQuery.trim().toLowerCase();
    const typeName = (c: CredentialSummary) => detectType(c, API_CREDENTIAL_TYPES, locale).name;
    const list = q
      ? vaultCredentials.filter(
          (c) =>
            c.label.toLowerCase().includes(q) ||
            c.service.toLowerCase().includes(q) ||
            typeName(c).toLowerCase().includes(q),
        )
      : [...vaultCredentials];
    list.sort((a, b) =>
      sortBy === 'name'
        ? a.label.localeCompare(b.label)
        : (sortBy === 'created' ? b.created_at : b.updated_at).localeCompare(
            sortBy === 'created' ? a.created_at : a.updated_at,
          ),
    );
    return list;
  }, [vaultCredentials, searchQuery, sortBy, locale]);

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
      void onRefreshServices?.();
    } catch (err) {
      setServiceError(err instanceof Error ? err.message : 'Impossible de supprimer le credential.');
    }
  }

  async function handleOAuthConnect(service: string) {
    setServiceError(null);
    const srv = services.find((s) => s.service === service);
    if (!srv) return;
    try {
      await onToggleService({ ...srv, connected: false });
      void loadVault();
    } catch (err) {
      setServiceError(
        err instanceof Error
          ? err.message
          : fmt(dict.services.oauthToggleFailed, { name: formatServiceLabel(service, locale) }),
      );
    }
  }

  return (
    <section aria-label={dict.services.sectionAria}>
      <div className="connections-header">
        <div>
          <h2 className="routine-title" style={{ margin: 0, fontSize: 20 }}>
            Credentials
          </h2>
          <p className="routine-trigger" style={{ margin: '4px 0 0' }}>
            Comptes et clés connectés, réutilisables dans chaque nœud du Studio.
          </p>
        </div>
        <button type="button" className="primary-btn" onClick={() => setModal({ open: true })}>
          Créer un credential
        </button>
      </div>

      <div className="connections-toolbar">
        <input
          type="search"
          className="connections-search"
          placeholder="Rechercher un credential…"
          aria-label="Rechercher un credential"
          value={searchQuery}
          onChange={(e) => setSearchQuery(e.target.value)}
        />
        <select
          className="connections-sort"
          aria-label="Trier"
          value={sortBy}
          onChange={(e) => setSortBy(e.target.value as SortKey)}
        >
          <option value="updated">Trier par dernière mise à jour</option>
          <option value="created">Trier par création</option>
          <option value="name">Trier par nom</option>
        </select>
      </div>

      {serviceError && (
        <div role="alert" className="error-summary" style={{ marginBottom: 16 }}>
          {serviceError}
        </div>
      )}

      {modal.open && (
        <CredentialModal
          editing={modal.editing}
          oauthServices={oauthServices}
          onOAuth={(service) => void handleOAuthConnect(service)}
          onClose={() => setModal({ open: false })}
          onSaved={() => {
            setModal({ open: false });
            void loadVault();
            void onRefreshServices?.();
          }}
        />
      )}

      {visibleCredentials.length > 0 ? (
        <div className="connection-list">
          {visibleCredentials.map((cred) => {
            const testResult = testResults[cred.id];
            return (
              <article key={cred.id} className="connection-row">
                <div className="connection-row-main">
                  <div className="icon-badge cred-logo">
                    <BrandLogo id={detectType(cred, API_CREDENTIAL_TYPES, locale).id} service={cred.service} size={28} />
                  </div>
                  <div>
                    <strong className="connection-row-title">{cred.label}</strong>
                    <p className="connection-row-subtitle">
                      {detectType(cred, API_CREDENTIAL_TYPES, locale).name}
                      <span className="connection-sep">|</span>
                      Mis à jour {relativeTime(cred.updated_at, locale)}
                      <span className="connection-sep">|</span>
                      Créé le{' '}
                      {new Date(cred.created_at).toLocaleDateString(locale, {
                        day: 'numeric',
                        month: 'long',
                        year: 'numeric',
                      })}
                    </p>
                  </div>
                </div>

                <div className="connection-row-actions">
                  {testResult && (
                    <span
                      className={`status-badge ${testResult.valid ? 'is-success' : 'is-error'}`}
                      style={{ fontSize: 11 }}
                    >
                      {testResult.valid ? '✓ ' : '✗ '}
                      {testResult.detail}
                    </span>
                  )}
                  <div className="cred-menu-wrap" onClick={(e) => e.stopPropagation()}>
                    <button
                      type="button"
                      className="ghost-btn"
                      aria-label={`Actions pour ${cred.label}`}
                      aria-haspopup="menu"
                      aria-expanded={menuId === cred.id}
                      onClick={() => {
                        setConfirmDeleteId(null);
                        setMenuId(menuId === cred.id ? null : cred.id);
                      }}
                    >
                      ⋮
                    </button>
                    {menuId === cred.id && (
                      <div className="cred-menu" role="menu">
                        <button
                          type="button"
                          role="menuitem"
                          disabled={testingCredId === cred.id}
                          onClick={() => {
                            setMenuId(null);
                            void handleTestCredential(cred);
                          }}
                        >
                          {testingCredId === cred.id ? 'Test…' : 'Tester'}
                        </button>
                        <button
                          type="button"
                          role="menuitem"
                          onClick={() => {
                            setMenuId(null);
                            setModal({ open: true, editing: cred });
                          }}
                        >
                          Modifier
                        </button>
                        {confirmDeleteId === cred.id ? (
                          <button
                            type="button"
                            role="menuitem"
                            className="is-danger"
                            onClick={() => {
                              setMenuId(null);
                              setConfirmDeleteId(null);
                              void handleDeleteCredential(cred);
                            }}
                          >
                            Confirmer la suppression
                          </button>
                        ) : (
                          <button
                            type="button"
                            role="menuitem"
                            className="is-danger"
                            onClick={() => setConfirmDeleteId(cred.id)}
                          >
                            Supprimer
                          </button>
                        )}
                      </div>
                    )}
                  </div>
                </div>
              </article>
            );
          })}
        </div>
      ) : (
        <div className="connections-empty">
          <h3 className="routine-title" style={{ margin: '0 0 6px' }}>
            {searchQuery.trim() ? 'Aucun credential ne correspond' : 'Aucun credential configuré'}
          </h3>
          <p className="routine-trigger" style={{ margin: '0 0 18px' }}>
            {searchQuery.trim()
              ? 'Essaie un autre mot-clé.'
              : 'Ajoute ton premier compte (Discord, Jenkins, GitHub, IA…) pour l’utiliser dans tes routines.'}
          </p>
          <button type="button" className="primary-btn" onClick={() => setModal({ open: true })}>
            Créer un credential
          </button>
        </div>
      )}
    </section>
  );
}
