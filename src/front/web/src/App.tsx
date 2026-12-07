import { Suspense, lazy, useEffect, useMemo, useState } from 'react';
import {
  BellIcon,
  NavIcon,
  OrbitBackdropSvg,
  OrbitBrandMark,
  ThemeIcon,
} from './components/ui/Icons';
import { StatusBadge } from './components/ui/StatusBadge';
import {
  DEFAULT_USER,
  FALLBACK_SERVICE_CATALOG,
  INITIAL_LOGS,
  INITIAL_SERVICES,
  INITIAL_WORKFLOWS,
} from './data/seedData';
import { HomeView } from './features/dashboard/HomeView';

const RoutinesView = lazy(() =>
  import('./features/routines/RoutinesView').then((m) => ({ default: m.RoutinesView })),
);
const ExplorerView = lazy(() =>
  import('./features/explorer/ExplorerView').then((m) => ({ default: m.ExplorerView })),
);
const ServicesView = lazy(() =>
  import('./features/services/ServicesView').then((m) => ({ default: m.ServicesView })),
);
const WorkflowBuilderModal = lazy(() =>
  import('./features/builder/WorkflowBuilderModal').then((m) => ({
    default: m.WorkflowBuilderModal,
  })),
);
const AuthModal = lazy(() =>
  import('./features/auth/AuthModal').then((m) => ({ default: m.AuthModal })),
);
import {
  createWorkflowRequest,
  deleteWorkflowRequest,
  fetchDiscoveryCatalog,
  fetchServicesStatus,
  fetchWorkflows,
  toggleServiceConnection,
  toggleWorkflowRequest,
} from './lib/api/client';
import type {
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
} from './types/api';

const NAV_ITEMS: { id: NavTab; label: string }[] = [
  { id: 'accueil', label: 'Accueil' },
  { id: 'routines', label: 'Routines' },
  { id: 'explorer', label: 'Explorer' },
  { id: 'services', label: 'Services' },
];

const SYNC_LABELS: Record<BackendSyncMode, { label: string; status: 'success' | 'running' }> = {
  live: { label: 'API Live', status: 'success' },
  'contract-mock': { label: 'Contrat OpenAPI', status: 'running' },
  offline: { label: 'Mode Démo Local', status: 'running' },
};

function readInitialTheme(): ThemeMode {
  const saved = window.localStorage.getItem('area_theme');
  if (saved === 'dark' || saved === 'light') return saved;
  return window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
}

export default function App() {
  const [theme, setTheme] = useState<ThemeMode>(readInitialTheme);
  const [activeTab, setActiveTab] = useState<NavTab>('accueil');
  const [user, setUser] = useState<UserProfileResponse | null>(DEFAULT_USER);

  const [catalog, setCatalog] = useState<ServiceItem[]>(FALLBACK_SERVICE_CATALOG);
  const [syncMode, setSyncMode] = useState<BackendSyncMode>('contract-mock');
  const [workflows, setWorkflows] = useState<WorkflowResponse[]>(INITIAL_WORKFLOWS);
  const [services, setServices] = useState<ServiceConnectionStatus[]>(INITIAL_SERVICES);
  const [logs, setLogs] = useState<ExecutionLogResponse[]>(INITIAL_LOGS);

  const [selectedWorkflowId, setSelectedWorkflowId] = useState<string | null>(null);
  const [showNotifications, setShowNotifications] = useState(false);
  const [showBuilder, setShowBuilder] = useState(false);
  const [showAuth, setShowAuth] = useState(false);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    window.localStorage.setItem('area_theme', theme);
  }, [theme]);

  useEffect(() => {
    let active = true;
    Promise.all([fetchDiscoveryCatalog(), fetchWorkflows(), fetchServicesStatus()]).then(
      ([disc, wfData, srvData]) => {
        if (!active) return;
        setCatalog(disc.services);
        setSyncMode(disc.syncMode);
        setWorkflows(wfData.items);
        setServices(srvData);
      },
    );
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    function onKeyDown(e: KeyboardEvent) {
      if (e.key === 'Escape' && showNotifications) {
        setShowNotifications(false);
      }
    }
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [showNotifications]);

  const activeCount = useMemo(
    () => workflows.filter((wf) => wf.enabled).length,
    [workflows],
  );

  const orbitClass = useMemo(() => {
    if (showBuilder || selectedWorkflowId !== null) return 'is-detail';
    if (showNotifications || activeTab === 'routines') return 'is-activity';
    return '';
  }, [activeTab, selectedWorkflowId, showBuilder, showNotifications]);

  function pushLog(summary: string, area?: WorkflowResponse) {
    const entry: ExecutionLogResponse = {
      id: Date.now(),
      area_id: area?.id ?? 'system',
      area_name: area?.name ?? 'Système AREA',
      summary,
      status: 'success',
      steps_count: area ? area.reactions.length : 1,
      trigger_payload: {},
      step_results: [],
      error_message: null,
      duration_ms: 84,
      executed_at: "À l'instant",
    };
    setLogs((prev) => [entry, ...prev]);
  }

  async function handleToggleWorkflow(workflow: WorkflowResponse) {
    const updated = await toggleWorkflowRequest(workflow);
    setWorkflows((prev) => prev.map((item) => (item.id === workflow.id ? updated : item)));
    pushLog(
      `Routine « ${updated.name} » ${updated.enabled ? 'activée' : 'mise en pause'}`,
      updated,
    );
  }

  function handleSimulateWorkflow(workflow: WorkflowResponse) {
    const logId = Date.now();
    const runningEntry: ExecutionLogResponse = {
      id: logId,
      area_id: workflow.id,
      area_name: workflow.name,
      summary: `Exécution de « ${workflow.name} » en cours...`,
      status: 'running',
      steps_count: workflow.reactions.length,
      trigger_payload: { simulated: true },
      step_results: [],
      error_message: null,
      duration_ms: null,
      executed_at: "À l'instant",
    };
    setLogs((prev) => [runningEntry, ...prev]);

    window.setTimeout(() => {
      setLogs((prev) =>
        prev.map((item) =>
          item.id === logId
            ? {
                ...item,
                status: 'success',
                summary: `Simulation réussie : ${workflow.name} (${workflow.reactions.length} réaction(s))`,
                duration_ms: 118,
              }
            : item,
        ),
      );
    }, 650);
  }

  async function handleCreateWorkflow(payload: WorkflowCreateRequest) {
    const created = await createWorkflowRequest(payload);
    setWorkflows((prev) => [created, ...prev]);
    pushLog(`Nouvelle routine « ${created.name} » déployée`, created);
    setActiveTab('accueil');
  }

  async function handleDeleteWorkflow(workflowId: string) {
    const target = workflows.find((w) => w.id === workflowId);
    await deleteWorkflowRequest(workflowId);
    setWorkflows((prev) => prev.filter((w) => w.id !== workflowId));
    if (selectedWorkflowId === workflowId) {
      setSelectedWorkflowId(null);
    }
    if (target) {
      pushLog(`Routine « ${target.name} » supprimée`, target);
    }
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
    pushLog(
      `Connecteur ${updated.display_name} ${updated.connected ? 'autorisé' : 'révoqué'}`,
    );
  }

  const syncMeta = SYNC_LABELS[syncMode];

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
            href="#accueil"
            className="brand-link"
            onClick={(e) => {
              e.preventDefault();
              setActiveTab('accueil');
              setSelectedWorkflowId(null);
            }}
          >
            <span className="brand-mark">
              <OrbitBrandMark size={34} />
            </span>
            <span>
              <span className="brand-name">area</span>
              <span className="brand-tag">Orbites · Web Client</span>
            </span>
          </a>
        </div>

        <nav className="nav-list" aria-label="Sections de l'application">
          {NAV_ITEMS.map((item) => (
            <button
              key={item.id}
              type="button"
              className={`nav-item ${activeTab === item.id ? 'is-active' : ''}`}
              aria-current={activeTab === item.id ? 'page' : undefined}
              onClick={() => {
                setActiveTab(item.id);
                setSelectedWorkflowId(null);
              }}
            >
              <NavIcon tab={item.id} />
              <span>{item.label}</span>
            </button>
          ))}
        </nav>

        <div className="sidebar-footer">
          <div className="server-card" aria-label="État du serveur AREA">
            <div className="server-card-row">
              <span className="server-label">Serveur /about.json</span>
              <StatusBadge status={syncMeta.status === 'success' ? 'success' : 'running'} />
            </div>
            <span className="server-label">{syncMeta.label}</span>
          </div>

          <button
            type="button"
            className="user-btn"
            onClick={() => setShowAuth(true)}
            aria-label="Gérer le compte et l'authentification"
          >
            <span>
              <strong>{user ? user.name : 'Invité'}</strong>
              <span className="user-meta">
                {user ? user.email : 'Se connecter (JWT / OIDC)'}
              </span>
            </span>
            <span className="meta-chip">{user ? 'Compte' : 'Auth'}</span>
          </button>
        </div>
      </aside>

      <main id="main-content" className="main-area">
        <div className="main-inner">
          <header className="top-header">
            <div>
              {activeTab === 'accueil' && (
                <>
                  <h1 className="display-title">
                    Moins de tâches.
                    <br />
                    Plus de temps.
                  </h1>
                  <p className="headline-subtitle">
                    Bonjour {user?.name ?? 'Alex'}, tes routines prennent le relais.
                  </p>
                </>
              )}
              {activeTab === 'routines' && (
                <>
                  <h1 className="display-title">Mes routines</h1>
                  <p className="headline-subtitle">
                    Pilote, simule et inspecte le journal instrumental de tes workflows AREA.
                  </p>
                </>
              )}
              {activeTab === 'explorer' && (
                <>
                  <h1 className="display-title">Explorer</h1>
                  <p className="headline-subtitle">
                    Modèles prêts à l&apos;emploi avec conditions et interpolation de variables.
                  </p>
                </>
              )}
              {activeTab === 'services' && (
                <>
                  <h1 className="display-title">Services</h1>
                  <p className="headline-subtitle">
                    Connecteurs OAuth2 PKCE et jetons chiffrés reliés à ton espace area.
                  </p>
                </>
              )}
            </div>

            <div className="header-actions">
              <button
                type="button"
                className="icon-btn"
                onClick={() => setTheme((prev) => (prev === 'light' ? 'dark' : 'light'))}
                aria-label={
                  theme === 'light' ? 'Activer le thème sombre' : 'Activer le thème clair'
                }
              >
                <ThemeIcon dark={theme === 'dark'} />
                <span>{theme === 'light' ? 'Sombre' : 'Clair'}</span>
              </button>

              <button
                type="button"
                className="icon-btn"
                aria-label={`Centre de notifications, ${logs.length} événements récents`}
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
                  aria-label="Journal des notifications récentes"
                >
                  <div className="notif-popover-header">
                    <h2 className="notif-popover-title">Journal d&apos;activité</h2>
                    <span className="meta-chip">{logs.length} entrées</span>
                  </div>
                  <div className="notif-list">
                    {logs.slice(0, 5).map((entry) => (
                      <div key={entry.id} className="notif-item">
                        <div className="notif-item-row">
                          <StatusBadge status={entry.status} />
                          <span className="notif-item-time">{entry.executed_at}</span>
                        </div>
                        <p className="notif-item-title">
                          {entry.summary ?? entry.area_name ?? 'Événement AREA'}
                        </p>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </header>

          <Suspense fallback={<p className="headline-subtitle">Chargement...</p>}>
            <div key={activeTab} className="view-stage">
              {activeTab === 'accueil' && (
                <HomeView
                  workflows={workflows}
                  logs={logs}
                  activeCount={activeCount}
                  selectedWorkflowId={selectedWorkflowId}
                  onSelectWorkflow={(wf) => setSelectedWorkflowId(wf ? wf.id : null)}
                  onToggleWorkflow={handleToggleWorkflow}
                  onOpenBuilder={() => setShowBuilder(true)}
                />
              )}

              {activeTab === 'routines' && (
                <RoutinesView
                  workflows={workflows}
                  logs={logs}
                  selectedWorkflowId={selectedWorkflowId}
                  onSelectWorkflow={(wf) => setSelectedWorkflowId(wf ? wf.id : null)}
                  onToggleWorkflow={handleToggleWorkflow}
                  onSimulateWorkflow={handleSimulateWorkflow}
                  onDeleteWorkflow={handleDeleteWorkflow}
                  onOpenBuilder={() => setShowBuilder(true)}
                />
              )}

              {activeTab === 'explorer' && (
                <ExplorerView onAdoptTemplate={handleAdoptTemplate} />
              )}

              {activeTab === 'services' && (
                <ServicesView services={services} onToggleService={handleToggleService} />
              )}
            </div>
          </Suspense>
        </div>
      </main>

      {showBuilder && (
        <Suspense fallback={null}>
          <WorkflowBuilderModal
            catalog={catalog}
            onClose={() => setShowBuilder(false)}
            onCreate={handleCreateWorkflow}
          />
        </Suspense>
      )}

      {showAuth && (
        <Suspense fallback={null}>
          <AuthModal
            user={user}
            onClose={() => setShowAuth(false)}
            onAuthenticated={(nextUser, note) => {
              setUser(nextUser);
              if (note) pushLog(note);
            }}
          />
        </Suspense>
      )}
    </div>
  );
}
