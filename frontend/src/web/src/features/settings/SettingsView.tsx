import { useEffect, useRef, useState, type ChangeEvent, type FormEvent } from 'react';
import { DownloadIcon, LogOutIcon, StatusIcon } from '../../components/ui/Icons';
import { StatusBadge } from '../../components/ui/StatusBadge';
import { useI18n, type LocaleCode } from '../../i18n';
import {
  deleteAccountRequest,
  fetchDiscoveryCatalog,
  getApiBaseUrl,
  logoutRequest,
  resetBackendSeedRequest,
  setApiBaseUrl,
  setStoredUser,
} from '../../lib/api/client';
import type {
  AccessibilityPrefs,
  AppRoute,
  BackendSyncMode,
  ExecutionLogResponse,
  FontScale,
  ServiceConnectionStatus,
  ThemeMode,
  UserProfileResponse,
  WorkflowCreateRequest,
  WorkflowResponse,
} from '../../types/api';

interface SettingsViewProps {
  user: UserProfileResponse | null;
  theme: ThemeMode;
  a11y: AccessibilityPrefs;
  syncMode: BackendSyncMode;
  workflows: WorkflowResponse[];
  services: ServiceConnectionStatus[];
  logs: ExecutionLogResponse[];
  onToggleTheme: () => void;
  onUpdateA11y: (patch: Partial<AccessibilityPrefs>) => void;
  onUpdateUser: (user: UserProfileResponse | null, note?: string) => void;
  onImportWorkflows: (items: WorkflowCreateRequest[]) => Promise<void>;
  onRefreshServer: () => Promise<void>;
  onNavigate: (route: AppRoute) => void;
}

function downloadJsonFile(filename: string, data: unknown) {
  const blob = new Blob([JSON.stringify(data, null, 2)], {
    type: 'application/json;charset=utf-8',
  });
  const url = URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

export function SettingsView({
  user,
  theme,
  a11y,
  syncMode,
  workflows,
  services,
  logs,
  onToggleTheme,
  onUpdateA11y,
  onUpdateUser,
  onImportWorkflows,
  onRefreshServer,
  onNavigate,
}: SettingsViewProps) {
  const { dict, locale, setLocale, fmt } = useI18n();
  const [name, setName] = useState(user?.name ?? dict.nav.guestName);
  const [email, setEmail] = useState(user?.email ?? '');
  const [selectedLocale, setSelectedLocale] = useState<LocaleCode>(locale);
  const [apiUrl, setApiUrl] = useState(getApiBaseUrl);
  const [serverProbeMsg, setServerProbeMsg] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [confirmDeleteText, setConfirmDeleteText] = useState('');
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    setSelectedLocale(locale);
  }, [locale]);

  function handleSaveProfile(e: FormEvent) {
    e.preventDefault();
    setErrorMsg(null);
    if (!user) {
      onNavigate('login');
      return;
    }
    if (name.trim().length < 2 || !email.includes('@')) {
      setErrorMsg(dict.settings.profile.validationError);
      return;
    }
    setLocale(selectedLocale);
    const updated: UserProfileResponse = {
      ...user,
      name: name.trim(),
      email: email.trim(),
      locale: selectedLocale,
    };
    setStoredUser(updated);
    onUpdateUser(updated, fmt(dict.settings.profile.updatedNote, { name: updated.name }));
    setFeedback(dict.settings.profile.savedFeedback);
  }

  async function handleSaveApiUrl(e: FormEvent) {
    e.preventDefault();
    setApiBaseUrl(apiUrl);
    const probe = await fetchDiscoveryCatalog();
    await onRefreshServer();
    setServerProbeMsg(
      probe.syncMode === 'offline'
        ? dict.settings.server.probeOffline
        : fmt(dict.settings.server.probeOnline, { count: probe.services.length }),
    );
  }

  async function handleResetBackendSeed() {
    setErrorMsg(null);
    const res = await resetBackendSeedRequest();
    if (!res) {
      setErrorMsg(dict.settings.server.resetError);
      return;
    }
    await onRefreshServer();
    setFeedback(dict.settings.server.resetFeedback);
  }

  function handleExportPortableTemplates() {
    const portable = {
      schema: 'solar.portable-templates.v1',
      exported_at: new Date().toISOString(),
      tokens_included: false,
      workflows: workflows.map((wf) => ({
        name: wf.name,
        description: wf.description,
        enabled: wf.enabled,
        trigger: wf.trigger,
        condition: wf.condition,
        reactions: wf.reactions,
      })),
    };
    downloadJsonFile('solar-workflows-portable.json', portable);
    setFeedback(fmt(dict.settings.server.exportedFeedback, { count: workflows.length }));
  }

  async function handleImportFile(e: ChangeEvent<HTMLInputElement>) {
    setErrorMsg(null);
    const file = e.target.files?.[0];
    if (!file) return;

    try {
      const text = await file.text();
      const parsed = JSON.parse(text) as { workflows?: WorkflowCreateRequest[] };
      if (!Array.isArray(parsed.workflows) || parsed.workflows.length === 0) {
        throw new Error(dict.settings.server.importInvalidArray);
      }
      const valid = parsed.workflows.filter(
        (item) =>
          typeof item.name === 'string' &&
          item.trigger &&
          Array.isArray(item.reactions) &&
          (item.reactions.length > 0 || Boolean(item.condition)),
      );
      if (valid.length === 0) {
        throw new Error(dict.settings.server.importNoValidRoutine);
      }
      await onImportWorkflows(valid);
      setFeedback(fmt(dict.settings.server.importedFeedback, { count: valid.length }));
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : dict.settings.server.importFailed);
    } finally {
      e.target.value = '';
    }
  }

  function handleExportGdprArchive() {
    const archive = {
      schema: 'solar.gdpr-portability.v1',
      exported_at: new Date().toISOString(),
      legal_basis: dict.settings.gdpr.legalBasis,
      profile: user,
      oauth_connections: services.map((s) => ({
        service: s.service,
        display_name: s.display_name,
        auth_type: s.auth_type,
        connected: s.connected,
        scopes: s.scopes,
        expires_at: s.expires_at,
      })),
      workflows,
      execution_logs: logs,
    };
    downloadJsonFile('solar-gdpr-export.json', archive);
    setFeedback(dict.settings.gdpr.archiveFeedback);
  }

  async function handleDeleteAccount() {
    if (confirmDeleteText.trim().toUpperCase() !== dict.settings.gdpr.confirmWord) {
      setErrorMsg(dict.settings.gdpr.confirmError);
      return;
    }
    try {
      await deleteAccountRequest();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : String(err));
      return;
    }
    onUpdateUser(null, dict.settings.gdpr.accountDeletedNote);
    onNavigate('login');
  }

  return (
    <div className="page-stack">
      {feedback && (
        <div className="notice-banner" role="status">
          <span style={{ display: 'inline-flex', alignItems: 'center', gap: 8 }}>
            <StatusIcon kind="success" />
            <span>{feedback}</span>
          </span>
          <button type="button" className="ghost-btn" onClick={() => setFeedback(null)}>
            {dict.common.close}
          </button>
        </div>
      )}

      {errorMsg && (
        <div className="error-summary" role="alert">
          {errorMsg}
        </div>
      )}

      <div className="settings-grid">
        <section className="outlined-card" aria-labelledby="settings-profile-title">
          <div className="section-header-row">
            <div>
              <span className="builder-step-tag">{dict.settings.profile.tag}</span>
              <h2 id="settings-profile-title" className="section-title">
                {dict.settings.profile.title}
              </h2>
            </div>
            {user ? (
              <StatusBadge status="success" />
            ) : (
              <span className="meta-chip">{dict.settings.profile.guestChip}</span>
            )}
          </div>

          {user ? (
            <form onSubmit={handleSaveProfile}>
              <div className="form-group">
                <label className="form-label" htmlFor="set-name">
                  {dict.settings.profile.displayNameLabel}
                </label>
                <input
                  id="set-name"
                  className="form-input"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="set-email">
                  {dict.settings.profile.emailLabel}
                </label>
                <input
                  id="set-email"
                  type="email"
                  className="form-input"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="set-locale">
                  {dict.settings.profile.localeLabel}
                </label>
                <select
                  id="set-locale"
                  className="form-select"
                  value={selectedLocale}
                  onChange={(e) => {
                    const next = e.target.value as LocaleCode;
                    setSelectedLocale(next);
                    setLocale(next);
                  }}
                >
                  <option value="fr">{dict.settings.profile.localeFr}</option>
                  <option value="en">{dict.settings.profile.localeEn}</option>
                </select>
              </div>

              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12, marginTop: 20 }}>
                <button type="submit" className="primary-btn">
                  {dict.settings.profile.saveBtn}
                </button>
                <button
                  type="button"
                  className="ghost-btn"
                  onClick={() => {
                    void logoutRequest();
                    onUpdateUser(null, dict.settings.profile.loggedOutNote);
                    onNavigate('login');
                  }}
                >
                  <LogOutIcon />
                  <span>{dict.settings.profile.logoutBtn}</span>
                </button>
              </div>
            </form>
          ) : (
            <div>
              <p className="routine-trigger">{dict.settings.profile.guestHint}</p>
              <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap', marginTop: 16 }}>
                <button
                  type="button"
                  className="primary-btn"
                  onClick={() => onNavigate('login')}
                >
                  {dict.settings.profile.goToLoginBtn}
                </button>
                <button
                  type="button"
                  className="secondary-btn"
                  onClick={() => onNavigate('register')}
                >
                  {dict.settings.profile.createAccountBtn}
                </button>
              </div>
            </div>
          )}
        </section>

        <section className="outlined-card" aria-labelledby="settings-a11y-title">
          <div className="section-header-row">
            <div>
              <span className="builder-step-tag">{dict.settings.appearance.tag}</span>
              <h2 id="settings-a11y-title" className="section-title">
                {dict.settings.appearance.title}
              </h2>
            </div>
          </div>

          <div className="setting-toggle-row">
            <div>
              <h3 className="routine-title">{dict.settings.appearance.darkThemeTitle}</h3>
              <p className="form-hint">{dict.settings.appearance.darkThemeHint}</p>
            </div>
            <button
              type="button"
              role="switch"
              aria-checked={theme === 'dark'}
              aria-label={dict.settings.appearance.darkThemeAria}
              className={`switch-btn ${theme === 'dark' ? 'is-on' : ''}`}
              onClick={onToggleTheme}
            >
              <span className="switch-track">
                <span className="switch-thumb" />
              </span>
            </button>
          </div>

          <div className="setting-toggle-row">
            <div>
              <h3 className="routine-title">{dict.settings.appearance.reducedMotionTitle}</h3>
              <p className="form-hint">{dict.settings.appearance.reducedMotionHint}</p>
            </div>
            <button
              type="button"
              role="switch"
              aria-checked={a11y.reducedMotion}
              aria-label={dict.settings.appearance.reducedMotionAria}
              className={`switch-btn ${a11y.reducedMotion ? 'is-on' : ''}`}
              onClick={() => onUpdateA11y({ reducedMotion: !a11y.reducedMotion })}
            >
              <span className="switch-track">
                <span className="switch-thumb" />
              </span>
            </button>
          </div>

          <div className="setting-toggle-row">
            <div>
              <h3 className="routine-title">{dict.settings.appearance.highContrastTitle}</h3>
              <p className="form-hint">{dict.settings.appearance.highContrastHint}</p>
            </div>
            <button
              type="button"
              role="switch"
              aria-checked={a11y.highContrastBorders}
              aria-label={dict.settings.appearance.highContrastAria}
              className={`switch-btn ${a11y.highContrastBorders ? 'is-on' : ''}`}
              onClick={() =>
                onUpdateA11y({ highContrastBorders: !a11y.highContrastBorders })
              }
            >
              <span className="switch-track">
                <span className="switch-thumb" />
              </span>
            </button>
          </div>

          <div className="form-group" style={{ marginTop: 16, marginBottom: 0 }}>
            <label className="form-label" htmlFor="set-font-scale">
              {dict.settings.appearance.fontScaleLabel}
            </label>
            <select
              id="set-font-scale"
              className="form-select"
              value={a11y.fontScale}
              onChange={(e) => onUpdateA11y({ fontScale: e.target.value as FontScale })}
            >
              <option value="100">{dict.settings.appearance.fontScale100}</option>
              <option value="115">{dict.settings.appearance.fontScale115}</option>
              <option value="130">{dict.settings.appearance.fontScale130}</option>
            </select>
          </div>

          <div style={{ marginTop: 16 }}>
            <button
              type="button"
              className="inline-link"
              onClick={() => onNavigate('accessibilite')}
            >
              {dict.settings.appearance.a11yStatementLink}
            </button>
          </div>
        </section>
      </div>

      <div className="settings-grid">
        <section className="outlined-card" aria-labelledby="settings-server-title">
          <div className="section-header-row">
            <div>
              <span className="builder-step-tag">{dict.settings.server.tag}</span>
              <h2 id="settings-server-title" className="section-title">
                {dict.settings.server.title}
              </h2>
            </div>
            <StatusBadge status={syncMode !== 'offline' ? 'success' : 'running'} />
          </div>

          <form onSubmit={handleSaveApiUrl}>
            <div className="form-group">
              <label className="form-label" htmlFor="set-api-url">
                {dict.settings.server.apiUrlLabel}
              </label>
              <input
                id="set-api-url"
                className="form-input"
                placeholder={dict.settings.server.apiUrlPlaceholder}
                value={apiUrl}
                onChange={(e) => setApiUrl(e.target.value)}
              />
              {serverProbeMsg && <p className="form-hint">{serverProbeMsg}</p>}
            </div>

            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10 }}>
              <button type="submit" className="secondary-btn">
                {dict.settings.server.testConnectionBtn}
              </button>
              <button
                type="button"
                className="ghost-btn"
                onClick={() => void handleResetBackendSeed()}
              >
                {dict.settings.server.resetSeedBtn}
              </button>
            </div>
          </form>

          <div className="divider-label">{dict.settings.server.portabilityDivider}</div>

          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12 }}>
            <button
              type="button"
              className="secondary-btn"
              onClick={handleExportPortableTemplates}
            >
              <DownloadIcon />
              <span>{dict.settings.server.exportBtn}</span>
            </button>

            <button
              type="button"
              className="ghost-btn"
              onClick={() => fileInputRef.current?.click()}
            >
              {dict.settings.server.importBtn}
            </button>
            <input
              ref={fileInputRef}
              type="file"
              accept="application/json,.json"
              style={{ display: 'none' }}
              onChange={handleImportFile}
            />
          </div>
        </section>

        <section className="danger-card" aria-labelledby="settings-gdpr-title">
          <div className="section-header-row">
            <div>
              <span className="builder-step-tag" style={{ color: 'var(--color-error)' }}>
                {dict.settings.gdpr.tag}
              </span>
              <h2 id="settings-gdpr-title" className="section-title">
                {dict.settings.gdpr.title}
              </h2>
            </div>
          </div>

          <p className="routine-trigger">{dict.settings.gdpr.description}</p>

          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12, marginBottom: 20 }}>
            <button
              type="button"
              className="secondary-btn"
              onClick={handleExportGdprArchive}
            >
              <DownloadIcon />
              <span>{dict.settings.gdpr.exportArchiveBtn}</span>
            </button>

            <button
              type="button"
              className="ghost-btn"
              onClick={() => onNavigate('confidentialite')}
            >
              {dict.settings.gdpr.privacyPolicyBtn}
            </button>
          </div>

          {!showDeleteConfirm ? (
            <button
              type="button"
              className="danger-btn"
              onClick={() => setShowDeleteConfirm(true)}
            >
              {dict.settings.gdpr.deleteAccountBtn}
            </button>
          ) : (
            <div
              className="builder-node"
              style={{ borderColor: 'var(--color-error)', marginBottom: 0 }}
            >
              <label className="form-label" htmlFor="gdpr-delete-confirm">
                {dict.settings.gdpr.confirmPromptPrefix}
                <strong>{dict.settings.gdpr.confirmWord}</strong>
                {dict.settings.gdpr.confirmPromptSuffix}
              </label>
              <div className="password-row" style={{ marginTop: 8 }}>
                <input
                  id="gdpr-delete-confirm"
                  className="form-input"
                  placeholder={dict.settings.gdpr.confirmWord}
                  value={confirmDeleteText}
                  onChange={(e) => setConfirmDeleteText(e.target.value)}
                />
                <button
                  type="button"
                  className="danger-btn"
                  onClick={() => void handleDeleteAccount()}
                >
                  {dict.common.confirm}
                </button>
                <button
                  type="button"
                  className="ghost-btn"
                  onClick={() => {
                    setShowDeleteConfirm(false);
                    setConfirmDeleteText('');
                  }}
                >
                  {dict.common.cancel}
                </button>
              </div>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
