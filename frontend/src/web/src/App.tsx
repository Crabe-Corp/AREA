import { Suspense, lazy, useCallback, useEffect, useMemo, useState } from 'react';
import { AppFooter } from './components/ui/AppFooter';
import {
  BellIcon,
  LogOutIcon,
  NavIcon,
  OrbitBackdropSvg,
  OrbitBrandMark,
  ThemeIcon,
} from './components/ui/Icons';
import { StatusBadge } from './components/ui/StatusBadge';
import {
  FALLBACK_SERVICE_CATALOG,
  INITIAL_LOGS,
  INITIAL_SERVICES,
  INITIAL_WORKFLOWS,
} from './data/seedData';
import { HomeView } from './features/dashboard/HomeView';
import {
  consumeOAuthCallbackFromUrl,
  createWorkflowRequest,
  deleteWorkflowRequest,
  dryRunWorkflowRequest,
  executeWorkflowRequest,
  fetchDiscoveryCatalog,
  fetchExecutionLogs,
  fetchServicesStatus,
  fetchWorkflows,
  getStoredUser,
  getWorkflowRequest,
  setStoredToken,
  setStoredUser,
  toggleServiceConnection,
  toggleWorkflowRequest,
  updateWorkflowRequest,
} from './lib/api/client';
import { routeToHref, useSpaRouter } from './lib/router';
import type {
  AccessibilityPrefs,
  AppRoute,
  BackendSyncMode,
  ExecutionLogResponse,
  NavTab,
  ServiceConnectionStatus,
  ServiceItem,
  ThemeMode,
  UserProfileResponse,
  WorkflowCreateRequest,
  WorkflowResponse,
  WorkflowTemplate,
  WorkflowUpdateRequest,
} from './types/api';

const WorkflowStudioView = lazy(() =>
  import('./features/builder/WorkflowStudioView').then((m) => ({
    default: m.WorkflowStudioView,
  })),
);
const RoutinesView = lazy(() =>
  import('./features/routines/RoutinesView').then((m) => ({ default: m.RoutinesView })),
);
const ExplorerView = lazy(() =>
  import('./features/explorer/ExplorerView').then((m) => ({ default: m.ExplorerView })),
);
const ServicesView = lazy(() =>
  import('./features/services/ServicesView').then((m) => ({ default: m.ServicesView })),
);
const SettingsView = lazy(() =>
  import('./features/settings/SettingsView').then((m) => ({ default: m.SettingsView })),
);
const AccessibilityView = lazy(() =>
  import('./features/legal/AccessibilityView').then((m) => ({ default: m.AccessibilityView })),
);
const LegalView = lazy(() =>
  import('./features/legal/LegalView').then((m) => ({ default: m.LegalView })),
);
const HelpView = lazy(() =>
  import('./features/help/HelpView').then((m) => ({ default: m.HelpView })),
);
const LoginPage = lazy(() =>
  import('./features/auth/LoginPage').then((m) => ({ default: m.LoginPage })),
);
const RegisterPage = lazy(() =>
  import('./features/auth/RegisterPage').then((m) => ({ default: m.RegisterPage })),
);

const NAV_ITEMS: { id: NavTab; label: string }[] = [
  { id: 'accueil', label: 'Accueil' },
  { id: 'builder', label: 'Studio' },
  { id: 'routines', label: 'Routines' },
  { id: 'explorer', label: 'Explorer' },
  { id: 'services', label: 'Services' },
];

const A11Y_STORAGE_KEY = 'solar_a11y_prefs';

function readInitialTheme(): ThemeMode {
  const saved = window.localStorage.getItem('solar_theme');
  if (saved === 'dark' || saved === 'light') return saved;
  return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
}

function readInitialA11y(): AccessibilityPrefs {
  try {
    const raw = window.localStorage.getItem(A11Y_STORAGE_KEY);
    if (raw) {
      const parsed = JSON.parse(raw) as Partial<AccessibilityPrefs>;
      return {
        reducedMotion: Boolean(parsed.reducedMotion),
        fontScale:
          parsed.fontScale === '115' || parsed.fontScale === '130' ? parsed.fontScale : '100',
        highContrastBorders: Boolean(parsed.highContrastBorders),
      };
    }
  } catch {
    // Stockage local invalide ignoré
  }
  return {
    reducedMotion: window.matchMedia('(prefers-reduced-motion: reduce)').matches,
    fontScale: '100',
    highContrastBorders: false,
  };
}

const ROUTE_TITLES_UI: Record<
  Exclude<AppRoute, 'accueil' | 'builder' | 'login' | 'register'>,
  { title: string; subtitle: string }
> = {
  routines: { title: 'Routines', subtitle: 'Active ou teste tes automatisations.' },
  explorer: { title: 'Explorer', subtitle: 'Modèles prêts à activer en un clic.' },
  services: { title: 'Services', subtitle: 'Applications reliées à ton compte.' },
  settings: { title: 'Paramètres', subtitle: 'Profil, affichage, serveur et données RGPD.' },
  accessibilite: { title: 'Accessibilité', subtitle: 'Préférences visuelles et conformité WCAG 2.1 AA.' },
  cgu: { title: 'Conditions & Mentions', subtitle: 'Cadre contractuel et mentions légales.' },
  confidentialite: { title: 'Confidentialité & RGPD', subtitle: 'Traitement des données et droits utilisateurs.' },
  aide: { title: 'Aide & Statut', subtitle: 'Diagnostic serveur et variables disponibles.' },
};

export default function App() {
  const { route, navigate } = useSpaRouter();
  const [theme, setTheme] = useState<ThemeMode>(readInitialTheme);
  const [a11y, setA11y] = useState<AccessibilityPrefs>(readInitialA11y);
  const [user, setUser] = useState<UserProfileResponse | null>(getStoredUser);

  const [catalog, setCatalog] = useState<ServiceItem[]>(FALLBACK_SERVICE_CATALOG);
  const [syncMode, setSyncMode] = useState<BackendSyncMode>('offline');
  const [serverTime, setServerTime] = useState<number | null>(null);
  const [clientHost, setClientHost] = useState<string | null>(null);
  const [healthChecks, setHealthChecks] = useState<Record<string, string> | null>(null);
  const [workflows, setWorkflows] = useState<WorkflowResponse[]>(INITIAL_WORKFLOWS);
  const [services, setServices] = useState<ServiceConnectionStatus[]>(INITIAL_SERVICES);
  const [logs, setLogs] = useState<ExecutionLogResponse[]>(INITIAL_LOGS);
  const [showNotifications, setShowNotifications] = useState(false);
  const [editingWorkflow, setEditingWorkflow] = useState<WorkflowResponse | null>(null);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    window.localStorage.setItem('solar_theme', theme);
  }, [theme]);

  useEffect(() => {
    document.documentElement.dataset.fontScale = a11y.fontScale;
    document.documentElement.dataset.contrast = a11y.highContrastBorders
      ? 'reinforced'
      : 'standard';
    document.documentElement.dataset.motion = a11y.reducedMotion ? 'reduced' : 'standard';
    window.localStorage.setItem(A11Y_STORAGE_KEY, JSON.stringify(a11y));
  }, [a11y]);

  const refreshServerData = useCallback(async () => {
    const [disc, wfData, srvData] = await Promise.all([
      fetchDiscoveryCatalog(),
      fetchWorkflows(),
      fetchServicesStatus(),
    ]);
    const liveLogs = await fetchExecutionLogs(wfData.items, wfData.fromBackend);
    setCatalog(disc.services);
    setSyncMode(disc.syncMode);
    setServerTime(disc.serverTime);
    setClientHost(disc.clientHost);
    setHealthChecks(disc.healthChecks);
    setWorkflows(wfData.items);
    setServices(srvData);
    setLogs(liveLogs);
  }, []);

  useEffect(() => {
    void refreshServerData();
  }, [refreshServerData, user?.id]);

  useEffect(() => {
    void (async () => {
      try {
        const outcome = await consumeOAuthCallbackFromUrl();
        if (!outcome) return;
        if (outcome.user) {
          setUser(outcome.user);
        }
        await refreshServerData();
        setLogs((prev) => [
          {
            id: Date.now(),
            area_id: 'system',
            area_name: 'Solar',
            summary: outcome.note,
            status: 'success',
            steps_count: 1,
            trigger_payload: {},
            step_results: [],
            error_message: null,
            duration_ms: 42,
            executed_at: "À l'instant",
          },
          ...prev,
        ]);
      } catch {
        // Callback OAuth2 invalide ou expiré ignoré
      }
    })();
  }, [refreshServerData]);

  useEffect(() => {
    function onKeyDown(e: KeyboardEvent) {
      if (e.key === 'Escape' && showNotifications) setShowNotifications(false);
    }
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [showNotifications]);

  const activeCount = useMemo(
    () => workflows.filter((wf) => wf.enabled).length,
    [workflows],
  );

  const orbitClass = useMemo(() => {
    if (route === 'builder' || route === 'settings') return 'is-detail';
    if (showNotifications || route === 'routines') return 'is-activity';
    return '';
  }, [route, showNotifications]);

  function toggleTheme() {
    setTheme((prev) => (prev === 'light' ? 'dark' : 'light'));
  }

  function pushLog(summary: string, area?: WorkflowResponse) {
    setLogs((prev) => [
      {
        id: Date.now(),
        area_id: area?.id ?? 'system',
        area_name: area?.name ?? 'Solar',
        summary,
        status: 'success',
        steps_count: area ? area.reactions.length : 1,
        trigger_payload: {},
        step_results: [],
        error_message: null,
        duration_ms: 84,
        executed_at: "À l'instant",
      },
      ...prev,
    ]);
  }

  async function handleToggleWorkflow(workflow: WorkflowResponse) {
    try {
      const updated = await toggleWorkflowRequest(workflow);
      setWorkflows((prev) => prev.map((item) => (item.id === workflow.id ? updated : item)));
    } catch (err) {
      pushLog(
        err instanceof Error ? err.message : `Activation refusée pour « ${workflow.name} »`,
        workflow,
      );
      setShowNotifications(true);
    }
  }

  async function handleSimulateWorkflow(workflow: WorkflowResponse) {
    const logId = Date.now();
    setLogs((prev) => [
      {
        id: logId,
        area_id: workflow.id,
        area_name: workflow.name,
        summary: `Dry-run backend de « ${workflow.name} »...`,
        status: 'running',
        steps_count: workflow.reactions.length,
        trigger_payload: { simulated: true },
        step_results: [],
        error_message: null,
        duration_ms: null,
        executed_at: "À l'instant",
      },
      ...prev,
    ]);

    try {
      const runRes = await dryRunWorkflowRequest(workflow.id);
      setLogs((prev) =>
        prev.map((item) =>
          item.id === logId
            ? {
                ...item,
                status: runRes.status,
                summary:
                  runRes.status === 'failed'
                    ? runRes.error_message ?? `Échec sur « ${workflow.name} »`
                    : `${workflow.name} exécutée (${runRes.steps_count} étape(s), ${runRes.duration_ms} ms)`,
                error_message: runRes.error_message,
                duration_ms: runRes.duration_ms,
              }
            : item,
        ),
      );
    } catch (err) {
      setLogs((prev) =>
        prev.map((item) =>
          item.id === logId
            ? {
                ...item,
                status: 'failed',
                summary: err instanceof Error ? err.message : `Erreur sur « ${workflow.name} »`,
              }
            : item,
        ),
      );
    }
  }

  async function handleExecuteWorkflow(workflow: WorkflowResponse) {
    const tempId = Date.now();
    setLogs((prev) => [
      {
        id: tempId,
        area_id: workflow.id,
        area_name: workflow.name,
        summary: `Exécution réelle de « ${workflow.name} »...`,
        status: 'running',
        steps_count: workflow.reactions.length,
        trigger_payload: {},
        step_results: [],
        error_message: null,
        duration_ms: null,
        executed_at: "À l'instant",
      },
      ...prev,
    ]);

    try {
      const runRes = await executeWorkflowRequest(workflow.id);
      setLogs((prev) =>
        prev.map((item) =>
          item.id === tempId
            ? {
                ...item,
                id: runRes.log_id ?? tempId,
                status: runRes.status,
                steps_count: runRes.steps_count,
                step_results: (runRes.step_results ?? []) as unknown as Record<string, unknown>[],
                summary:
                  runRes.status === 'failed'
                    ? runRes.error_message ?? `Échec sur « ${workflow.name} »`
                    : `${workflow.name} exécutée (${runRes.steps_count} étape(s), ${runRes.duration_ms} ms)`,
                error_message: runRes.error_message,
                duration_ms: runRes.duration_ms,
              }
            : item,
        ),
      );
    } catch (err) {
      setLogs((prev) =>
        prev.map((item) =>
          item.id === tempId
            ? {
                ...item,
                status: 'failed',
                summary: err instanceof Error ? err.message : `Erreur sur « ${workflow.name} »`,
              }
            : item,
        ),
      );
    }
  }

  async function handleCreateWorkflow(payload: WorkflowCreateRequest) {
    const { workflow: created, pausedFallback } = await createWorkflowRequest(payload);
    setWorkflows((prev) => [created, ...prev]);
    setEditingWorkflow(null);
    pushLog(
      pausedFallback
        ? `Routine « ${created.name} » enregistrée en BDD (en pause : microservice externe hors-ligne)`
        : `Routine « ${created.name} » enregistrée`,
      created,
    );
    navigate('routines');
  }

  async function handleEditWorkflow(workflow: WorkflowResponse) {
    try {
      const fresh = await getWorkflowRequest(workflow.id);
      setEditingWorkflow(fresh);
    } catch {
      setEditingWorkflow(workflow);
    }
    navigate('builder');
  }

  async function handleUpdateWorkflow(workflowId: string, payload: WorkflowUpdateRequest) {
    const { workflow: updated, pausedFallback } = await updateWorkflowRequest(workflowId, payload);
    setWorkflows((prev) => prev.map((w) => (w.id === workflowId ? updated : w)));
    setEditingWorkflow(null);
    pushLog(
      pausedFallback
        ? `Routine « ${updated.name} » mise à jour (en pause : microservice externe hors-ligne)`
        : `Routine « ${updated.name} » mise à jour`,
      updated,
    );
    navigate('routines');
  }

  async function handleImportWorkflows(items: WorkflowCreateRequest[]) {
    const createdItems: WorkflowResponse[] = [];
    for (const item of items) {
      const res = await createWorkflowRequest(item);
      createdItems.push(res.workflow);
    }
    setWorkflows((prev) => [...createdItems, ...prev]);
    pushLog(`${createdItems.length} routine(s) importée(s)`);
  }

  async function handleDeleteWorkflow(workflowId: string) {
    await deleteWorkflowRequest(workflowId);
    setWorkflows((prev) => prev.filter((w) => w.id !== workflowId));
  }

  async function handleAdoptTemplate(template: WorkflowTemplate) {
    await handleCreateWorkflow({
      name: template.name,
      description: template.description,
      enabled: true,
      trigger: template.trigger,
      condition: template.condition,
      reactions: template.reactions,
    });
  }

  async function handleToggleService(service: ServiceConnectionStatus) {
    const updated = await toggleServiceConnection(service);
    setServices((prev) =>
      prev.map((item) => (item.service === service.service ? updated : item)),
    );
  }

  function handleLogout() {
    setStoredToken(null);
    setStoredUser(null);
    setUser(null);
    navigate('login');
  }

  if (route === 'login' || route === 'register') {
    return (
      <Suspense fallback={null}>
        {route === 'login' ? (
          <LoginPage
            theme={theme}
            currentUser={user}
            onToggleTheme={toggleTheme}
            onNavigate={navigate}
            onAuthenticated={(nextUser, note) => {
              setUser(nextUser);
              pushLog(note);
            }}
          />
        ) : (
          <RegisterPage
            theme={theme}
            currentUser={user}
            onToggleTheme={toggleTheme}
            onNavigate={navigate}
            onAuthenticated={(nextUser, note) => {
              setUser(nextUser);
              pushLog(note);
            }}
          />
        )}
      </Suspense>
    );
  }

  const isStudio = route === 'builder';
  const headerMeta =
    route !== 'accueil' && route !== 'builder' ? ROUTE_TITLES_UI[route] : null;

  return (
    <div className="app-shell">
      <a href="#main-content" className="skip-link">
        Aller au contenu principal
      </a>

      <div className={`orbit-backdrop ${orbitClass}`} aria-hidden="true">
        <OrbitBackdropSvg />
      </div>

      <aside className="sidebar" aria-label="Navigation principale">
        <div className="brand-row">
          <a
            href={routeToHref('accueil')}
            className="brand-link"
            onClick={(e) => {
              e.preventDefault();
              navigate('accueil');
            }}
          >
            <span className="brand-mark">
              <OrbitBrandMark size={28} />
            </span>
            <span className="brand-name">Solar</span>
          </a>
        </div>

        <nav className="nav-list" aria-label="Menu">
          {NAV_ITEMS.map((item) => (
            <button
              key={item.id}
              type="button"
              className={`nav-item ${route === item.id ? 'is-active' : ''}`}
              aria-current={route === item.id ? 'page' : undefined}
              onClick={() => navigate(item.id)}
            >
              <NavIcon tab={item.id} />
              <span>{item.label}</span>
            </button>
          ))}
        </nav>

        <div className="sidebar-footer">
          {user ? (
            <>
              <button
                type="button"
                className={`user-btn ${route === 'settings' ? 'is-active' : ''}`}
                onClick={() => navigate('settings')}
                aria-label="Paramètres du compte"
              >
                <span style={{ minWidth: 0 }}>
                  <strong>{user.name}</strong>
                  <span className="user-meta">Paramètres</span>
                </span>
              </button>
              <button
                type="button"
                className="icon-btn"
                style={{ border: 'none', background: 'transparent' }}
                onClick={handleLogout}
                aria-label="Se déconnecter"
                title="Se déconnecter"
              >
                <LogOutIcon />
              </button>
            </>
          ) : (
            <button
              type="button"
              className="secondary-btn"
              style={{ width: '100%' }}
              onClick={() => navigate('login')}
            >
              Connexion
            </button>
          )}
        </div>
      </aside>

      <main
        id="main-content"
        className={`main-area ${isStudio ? 'is-studio-main' : ''}`}
      >
        <div className={`main-inner ${isStudio ? 'is-studio' : ''}`}>
          {!isStudio && (
            <header className="top-header">
              <div>
                {route === 'accueil' ? (
                  <>
                    <h1 className="display-title">
                      Bonjour {user?.name ?? 'Invité'}
                    </h1>
                    <p className="headline-subtitle">
                      Moins de tâches, plus de temps.
                    </p>
                  </>
                ) : (
                  headerMeta && (
                    <>
                      <h1 className="display-title">{headerMeta.title}</h1>
                      <p className="headline-subtitle">{headerMeta.subtitle}</p>
                    </>
                  )
                )}
              </div>

              <div className="header-actions">
                <button
                  type="button"
                  className="icon-btn"
                  onClick={toggleTheme}
                  aria-label={
                    theme === 'light' ? 'Activer le thème sombre' : 'Activer le thème clair'
                  }
                >
                  <ThemeIcon dark={theme === 'dark'} />
                </button>

                <button
                  type="button"
                  className="icon-btn"
                  aria-label={`Notifications (${logs.length})`}
                  aria-expanded={showNotifications}
                  onClick={() => setShowNotifications((open) => !open)}
                >
                  <BellIcon />
                  <span className="notif-count" aria-hidden="true">
                    {logs.length}
                  </span>
                </button>

                {showNotifications && (
                  <div
                    className="notif-popover"
                    role="region"
                    aria-label="Activité récente"
                  >
                    <div className="notif-popover-header">
                      <h2 className="notif-popover-title">Activité récente</h2>
                    </div>
                    <div className="notif-list">
                      {logs.slice(0, 4).map((entry) => (
                        <div key={entry.id} className="notif-item">
                          <div className="notif-item-row">
                            <StatusBadge status={entry.status} />
                            <span className="notif-item-time">{entry.executed_at}</span>
                          </div>
                          <p className="notif-item-title">
                            {entry.summary ?? entry.area_name ?? 'Événement'}
                          </p>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </header>
          )}

          <Suspense fallback={null}>
            <div key={route} className="view-stage">
              {route === 'accueil' && (
                <HomeView
                  workflows={workflows}
                  logs={logs}
                  activeCount={activeCount}
                  onToggleWorkflow={handleToggleWorkflow}
                  onOpenBuilder={() => {
                    setEditingWorkflow(null);
                    navigate('builder');
                  }}
                />
              )}

              {route === 'builder' && (
                <WorkflowStudioView
                  catalog={catalog}
                  theme={theme}
                  editingWorkflow={editingWorkflow}
                  onCreate={handleCreateWorkflow}
                  onUpdate={handleUpdateWorkflow}
                  onCancelEdit={() => setEditingWorkflow(null)}
                  onNavigate={navigate}
                />
              )}

              {route === 'routines' && (
                <RoutinesView
                  workflows={workflows}
                  onToggleWorkflow={handleToggleWorkflow}
                  onSimulateWorkflow={handleSimulateWorkflow}
                  onExecuteWorkflow={handleExecuteWorkflow}
                  onEditWorkflow={handleEditWorkflow}
                  onDeleteWorkflow={handleDeleteWorkflow}
                  onOpenBuilder={() => {
                    setEditingWorkflow(null);
                    navigate('builder');
                  }}
                />
              )}

              {route === 'explorer' && (
                <ExplorerView onAdoptTemplate={handleAdoptTemplate} />
              )}

              {route === 'services' && (
                <ServicesView services={services} onToggleService={handleToggleService} />
              )}

              {route === 'settings' && (
                <SettingsView
                  user={user}
                  theme={theme}
                  a11y={a11y}
                  syncMode={syncMode}
                  workflows={workflows}
                  services={services}
                  logs={logs}
                  onToggleTheme={toggleTheme}
                  onUpdateA11y={(patch) => setA11y((prev) => ({ ...prev, ...patch }))}
                  onUpdateUser={(nextUser, note) => {
                    setUser(nextUser);
                    if (note) pushLog(note);
                  }}
                  onImportWorkflows={handleImportWorkflows}
                  onRefreshServer={refreshServerData}
                  onNavigate={navigate}
                />
              )}

              {route === 'accessibilite' && (
                <AccessibilityView
                  theme={theme}
                  a11y={a11y}
                  onToggleTheme={toggleTheme}
                  onUpdateA11y={(patch) => setA11y((prev) => ({ ...prev, ...patch }))}
                />
              )}

              {(route === 'cgu' || route === 'confidentialite') && (
                <LegalView section={route} onNavigate={navigate} />
              )}

              {route === 'aide' && (
                <HelpView
                  catalog={catalog}
                  syncMode={syncMode}
                  serverTime={serverTime}
                  clientHost={clientHost}
                  healthChecks={healthChecks}
                  onRefresh={refreshServerData}
                  onOpenBuilder={() => navigate('builder')}
                  onNavigate={navigate}
                />
              )}
            </div>
          </Suspense>
        </div>

        {!isStudio && (
          <AppFooter
            currentRoute={route}
            isAuthenticated={Boolean(user)}
            onNavigate={navigate}
          />
        )}
      </main>
    </div>
  );
}
