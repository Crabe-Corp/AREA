import { useRef, useState, type ChangeEvent, type FormEvent } from 'react';
import { DownloadIcon, LogOutIcon, StatusIcon } from '../../components/ui/Icons';
import { StatusBadge } from '../../components/ui/StatusBadge';
import {
  deleteAccountRequest,
  fetchDiscoveryCatalog,
  getApiBaseUrl,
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
  const [name, setName] = useState(user?.name ?? 'Invité');
  const [email, setEmail] = useState(user?.email ?? '');
  const [locale, setLocale] = useState<'fr' | 'en'>(
    user?.locale === 'en' ? 'en' : 'fr',
  );
  const [apiUrl, setApiUrl] = useState(getApiBaseUrl);
  const [serverProbeMsg, setServerProbeMsg] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [confirmDeleteText, setConfirmDeleteText] = useState('');
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  function handleSaveProfile(e: FormEvent) {
    e.preventDefault();
    setErrorMsg(null);
    if (!user) {
      onNavigate('login');
      return;
    }
    if (name.trim().length < 2 || !email.includes('@')) {
      setErrorMsg('Renseigne un nom (2 caractères min.) et une adresse e-mail valide.');
      return;
    }
    const updated: UserProfileResponse = {
      ...user,
      name: name.trim(),
      email: email.trim(),
      locale,
    };
    setStoredUser(updated);
    onUpdateUser(updated, `Profil mis à jour (${updated.name})`);
    setFeedback('Modifications du profil enregistrées.');
  }

  async function handleSaveApiUrl(e: FormEvent) {
    e.preventDefault();
    setApiBaseUrl(apiUrl);
    const probe = await fetchDiscoveryCatalog();
    await onRefreshServer();
    setServerProbeMsg(
      probe.syncMode === 'offline'
        ? 'Serveur injoignable : bascule automatique en mode démonstration local.'
        : `Serveur joint (/about.json) · ${probe.services.length} services disponibles.`,
    );
  }

  async function handleResetBackendSeed() {
    setErrorMsg(null);
    const res = await resetBackendSeedRequest();
    if (!res) {
      setErrorMsg('Impossible de joindre le backend pour réinitialiser les données de test.');
      return;
    }
    await onRefreshServer();
    setFeedback('Données de test du backend réinitialisées depuis le seeder BDD.');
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
    setFeedback(`${workflows.length} routine(s) exportée(s) sans aucun jeton secret.`);
  }

  async function handleImportFile(e: ChangeEvent<HTMLInputElement>) {
    setErrorMsg(null);
    const file = e.target.files?.[0];
    if (!file) return;

    try {
      const text = await file.text();
      const parsed = JSON.parse(text) as { workflows?: WorkflowCreateRequest[] };
      if (!Array.isArray(parsed.workflows) || parsed.workflows.length === 0) {
        throw new Error('Fichier JSON invalide : tableau "workflows" manquant ou vide.');
      }
      const valid = parsed.workflows.filter(
        (item) =>
          typeof item.name === 'string' &&
          item.trigger &&
          Array.isArray(item.reactions) &&
          item.reactions.length > 0,
      );
      if (valid.length === 0) {
        throw new Error('Aucune routine Solar valide détectée dans ce fichier.');
      }
      await onImportWorkflows(valid);
      setFeedback(`${valid.length} routine(s) importée(s) avec succès.`);
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : "Échec de l'import JSON.");
    } finally {
      e.target.value = '';
    }
  }

  function handleExportGdprArchive() {
    const archive = {
      schema: 'solar.gdpr-portability.v1',
      exported_at: new Date().toISOString(),
      legal_basis: 'RGPD Art. 20 — Droit à la portabilité des données',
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
    downloadJsonFile('solar-export-donnees-rgpd.json', archive);
    setFeedback('Archive personnelle RGPD générée et téléchargée en JSON.');
  }

  async function handleDeleteAccount() {
    if (confirmDeleteText.trim().toUpperCase() !== 'SUPPRIMER') {
      setErrorMsg('Saisis exactement le mot SUPPRIMER pour confirmer la clôture du compte.');
      return;
    }
    await deleteAccountRequest();
    onUpdateUser(null, 'Compte supprimé conformément au droit à l’oubli RGPD');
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
            Fermer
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
              <span className="builder-step-tag">Compte & Session · MVP-07</span>
              <h2 id="settings-profile-title" className="section-title">
                Profil utilisateur
              </h2>
            </div>
            {user ? (
              <StatusBadge status="success" />
            ) : (
              <span className="meta-chip">Mode invité</span>
            )}
          </div>

          {user ? (
            <form onSubmit={handleSaveProfile}>
              <div className="form-group">
                <label className="form-label" htmlFor="set-name">
                  Nom d&apos;affichage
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
                  Adresse e-mail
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
                  Langue de l&apos;espace (i18n · FIN-04)
                </label>
                <select
                  id="set-locale"
                  className="form-select"
                  value={locale}
                  onChange={(e) => setLocale(e.target.value as 'fr' | 'en')}
                >
                  <option value="fr">Français (fr)</option>
                  <option value="en">English (en)</option>
                </select>
              </div>

              <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12, marginTop: 20 }}>
                <button type="submit" className="primary-btn">
                  Enregistrer le profil
                </button>
                <button
                  type="button"
                  className="ghost-btn"
                  onClick={() => {
                    setStoredUser(null);
                    onUpdateUser(null, 'Session déconnectée');
                    onNavigate('login');
                  }}
                >
                  <LogOutIcon />
                  <span>Se déconnecter</span>
                </button>
              </div>
            </form>
          ) : (
            <div>
              <p className="routine-trigger">
                Aucune session authentifiée active. Connecte-toi pour synchroniser tes routines
                avec le serveur Solar.
              </p>
              <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap', marginTop: 16 }}>
                <button
                  type="button"
                  className="primary-btn"
                  onClick={() => onNavigate('login')}
                >
                  Aller à la connexion
                </button>
                <button
                  type="button"
                  className="secondary-btn"
                  onClick={() => onNavigate('register')}
                >
                  Créer un compte
                </button>
              </div>
            </div>
          )}
        </section>

        <section className="outlined-card" aria-labelledby="settings-a11y-title">
          <div className="section-header-row">
            <div>
              <span className="builder-step-tag">Charte AREA · WCAG 2.1 AA</span>
              <h2 id="settings-a11y-title" className="section-title">
                Apparence & Accessibilité
              </h2>
            </div>
          </div>

          <div className="setting-toggle-row">
            <div>
              <h3 className="routine-title">Thème sombre instrumental</h3>
              <p className="form-hint">
                Bascule entre Fond Clair (#F4F7FC) et Fond Sombre (#101824).
              </p>
            </div>
            <button
              type="button"
              role="switch"
              aria-checked={theme === 'dark'}
              aria-label="Activer le thème sombre"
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
              <h3 className="routine-title">Désactiver les transitions orbitales</h3>
              <p className="form-hint">
                Coupe la parallaxe 8 px et les glissements de page (&le; 180 ms).
              </p>
            </div>
            <button
              type="button"
              role="switch"
              aria-checked={a11y.reducedMotion}
              aria-label="Désactiver les transitions et mouvements"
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
              <h3 className="routine-title">Contours renforcés (2 px)</h3>
              <p className="form-hint">
                Accentue la délimitation des cartes, champs et boutons.
              </p>
            </div>
            <button
              type="button"
              role="switch"
              aria-checked={a11y.highContrastBorders}
              aria-label="Activer les contours renforcés"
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
              Échelle typographique
            </label>
            <select
              id="set-font-scale"
              className="form-select"
              value={a11y.fontScale}
              onChange={(e) => onUpdateA11y({ fontScale: e.target.value as FontScale })}
            >
              <option value="100">100 % — Taille standard Roboto</option>
              <option value="115">115 % — Lecture agrandie</option>
              <option value="130">130 % — Confort visuel maximal</option>
            </select>
          </div>

          <div style={{ marginTop: 16 }}>
            <button
              type="button"
              className="inline-link"
              onClick={() => onNavigate('accessibilite')}
            >
              Consulter la déclaration complète d&apos;accessibilité WCAG 2.1 AA →
            </button>
          </div>
        </section>
      </div>

      <div className="settings-grid">
        <section className="outlined-card" aria-labelledby="settings-server-title">
          <div className="section-header-row">
            <div>
              <span className="builder-step-tag">Serveur & Portabilité · ENG-TEMPLATES</span>
              <h2 id="settings-server-title" className="section-title">
                API Backend & Modèles JSON
              </h2>
            </div>
            <StatusBadge status={syncMode !== 'offline' ? 'success' : 'running'} />
          </div>

          <form onSubmit={handleSaveApiUrl}>
            <div className="form-group">
              <label className="form-label" htmlFor="set-api-url">
                URL du serveur d&apos;application Solar (vide = proxy local :8080)
              </label>
              <input
                id="set-api-url"
                className="form-input"
                placeholder="Ex. http://localhost:8080"
                value={apiUrl}
                onChange={(e) => setApiUrl(e.target.value)}
              />
              {serverProbeMsg && <p className="form-hint">{serverProbeMsg}</p>}
            </div>

            <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10 }}>
              <button type="submit" className="secondary-btn">
                Tester la connexion /about.json
              </button>
              <button
                type="button"
                className="ghost-btn"
                onClick={handleResetBackendSeed}
              >
                Réinitialiser le seed BDD
              </button>
            </div>
          </form>

          <div className="divider-label">Portabilité des workflows sans secrets</div>

          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12 }}>
            <button
              type="button"
              className="secondary-btn"
              onClick={handleExportPortableTemplates}
            >
              <DownloadIcon />
              <span>Exporter les routines (.json)</span>
            </button>

            <button
              type="button"
              className="ghost-btn"
              onClick={() => fileInputRef.current?.click()}
            >
              Importer un fichier .json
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
                Vie privée & Conformité · SEC-GDPR
              </span>
              <h2 id="settings-gdpr-title" className="section-title">
                Données personnelles & Droit à l&apos;oubli
              </h2>
            </div>
          </div>

          <p className="routine-trigger">
            Conformément aux articles 17 et 20 du RGPD, tu peux récupérer une copie intégrale de
            tes données (profil, état des connecteurs sans jetons secrets, workflows et journaux)
            ou supprimer définitivement ton compte.
          </p>

          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12, marginBottom: 20 }}>
            <button
              type="button"
              className="secondary-btn"
              onClick={handleExportGdprArchive}
            >
              <DownloadIcon />
              <span>Exporter mes données RGPD (JSON)</span>
            </button>

            <button
              type="button"
              className="ghost-btn"
              onClick={() => onNavigate('confidentialite')}
            >
              Politique de confidentialité
            </button>
          </div>

          {!showDeleteConfirm ? (
            <button
              type="button"
              className="danger-btn"
              onClick={() => setShowDeleteConfirm(true)}
            >
              Supprimer mon compte (DELETE /me)
            </button>
          ) : (
            <div className="builder-node" style={{ borderColor: 'var(--color-error)', marginBottom: 0 }}>
              <label className="form-label" htmlFor="gdpr-delete-confirm">
                Tape <strong>SUPPRIMER</strong> pour confirmer l&apos;effacement irréversible :
              </label>
              <div className="password-row" style={{ marginTop: 8 }}>
                <input
                  id="gdpr-delete-confirm"
                  className="form-input"
                  placeholder="SUPPRIMER"
                  value={confirmDeleteText}
                  onChange={(e) => setConfirmDeleteText(e.target.value)}
                />
                <button
                  type="button"
                  className="danger-btn"
                  onClick={handleDeleteAccount}
                >
                  Confirmer
                </button>
                <button
                  type="button"
                  className="ghost-btn"
                  onClick={() => {
                    setShowDeleteConfirm(false);
                    setConfirmDeleteText('');
                  }}
                >
                  Annuler
                </button>
              </div>
            </div>
          )}
        </section>
      </div>
    </div>
  );
}
