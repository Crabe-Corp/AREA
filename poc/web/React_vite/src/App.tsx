import { useMemo, useState, type FormEvent } from 'react';
import {
  INITIAL_ACTIVITIES,
  INITIAL_ROUTINES,
  INITIAL_SERVICES,
  ROUTINE_TEMPLATES,
  type ActivityEvent,
  type BadgeTone,
  type IconName,
  type NavTab,
  type Routine,
  type RoutineTemplate,
  type ServiceIntegration,
} from './data/mockData';
import {
  ArrowRightIcon,
  BellIcon,
  CheckIcon,
  NavIcon,
  PlusIcon,
  RoutineIcon,
} from './components/Icons';

const NAV_ITEMS: { id: NavTab; label: string }[] = [
  { id: 'accueil', label: 'Accueil' },
  { id: 'routines', label: 'Routines' },
  { id: 'explorer', label: 'Explorer' },
  { id: 'services', label: 'Services' },
];

export default function App() {
  const [activeTab, setActiveTab] = useState<NavTab>('accueil');
  const [routines, setRoutines] = useState<Routine[]>(INITIAL_ROUTINES);
  const [activities, setActivities] = useState<ActivityEvent[]>(INITIAL_ACTIVITIES);
  const [services, setServices] = useState<ServiceIntegration[]>(INITIAL_SERVICES);
  const [routineFilter, setRoutineFilter] = useState<'all' | 'active' | 'paused'>('all');
  const [categoryFilter, setCategoryFilter] = useState<string>('Tous');
  const [showNotifications, setShowNotifications] = useState(false);
  const [showCreateModal, setShowCreateModal] = useState(false);

  const [newTitle, setNewTitle] = useState('');
  const [newTrigger, setNewTrigger] = useState('Quand un fichier est déposé dans Drive');
  const [newAction, setNewAction] = useState('Envoyer une confirmation sur Discord');
  const [newTone, setNewTone] = useState<BadgeTone>('lavender');
  const [newIcon, setNewIcon] = useState<IconName>('sparkles');

  const activeCount = useMemo(
    () => routines.filter((routine) => routine.active).length,
    [routines],
  );

  const homeRoutines = useMemo(
    () => routines.filter((routine) => routine.pinnedHome || routine.active),
    [routines],
  );

  const filteredRoutines = useMemo(() => {
    if (routineFilter === 'active') return routines.filter((r) => r.active);
    if (routineFilter === 'paused') return routines.filter((r) => !r.active);
    return routines;
  }, [routines, routineFilter]);

  const filteredTemplates = useMemo(() => {
    if (categoryFilter === 'Tous') return ROUTINE_TEMPLATES;
    return ROUTINE_TEMPLATES.filter((tpl) => tpl.category === categoryFilter);
  }, [categoryFilter]);

  const latestActivity = activities[0];

  function toggleRoutine(id: string) {
    setRoutines((prev) =>
      prev.map((routine) =>
        routine.id === id ? { ...routine, active: !routine.active } : routine,
      ),
    );
  }

  function simulateRoutine(routine: Routine) {
    const entry: ActivityEvent = {
      id: `act-${Date.now()}`,
      title: routine.lastSummary || routine.action,
      timeAgo: "À l'instant",
      status: "Tout s'est bien passé",
    };
    setActivities((prev) => [entry, ...prev]);
  }

  function handleCreateRoutine(event: FormEvent) {
    event.preventDefault();
    const cleanTitle = newTitle.trim() || 'Nouvelle routine automatique';
    const created: Routine = {
      id: `r-${Date.now()}`,
      title: cleanTitle,
      trigger: newTrigger.trim(),
      action: newAction.trim(),
      icon: newIcon,
      tone: newTone,
      active: true,
      pinnedHome: true,
      lastSummary: newAction.trim(),
    };
    setRoutines((prev) => [created, ...prev]);
    setActivities((prev) => [
      {
        id: `act-${Date.now()}`,
        title: `Routine « ${cleanTitle} » activée`,
        timeAgo: "À l'instant",
        status: "Tout s'est bien passé",
      },
      ...prev,
    ]);
    setNewTitle('');
    setShowCreateModal(false);
  }

  function adoptTemplate(template: RoutineTemplate) {
    const created: Routine = {
      id: `r-${Date.now()}`,
      title: template.title,
      trigger: template.trigger,
      action: template.action,
      icon: template.icon,
      tone: template.tone,
      active: true,
      pinnedHome: true,
      lastSummary: template.action,
    };
    setRoutines((prev) => [created, ...prev]);
    setActivities((prev) => [
      {
        id: `act-${Date.now()}`,
        title: `Modèle « ${template.title} » ajouté`,
        timeAgo: "À l'instant",
        status: "Tout s'est bien passé",
      },
      ...prev,
    ]);
    setActiveTab('accueil');
  }

  function toggleService(id: string) {
    setServices((prev) =>
      prev.map((srv) =>
        srv.id === id
          ? {
              ...srv,
              connected: !srv.connected,
              account: !srv.connected ? 'alex@neuille.app' : 'Non connecté',
            }
          : srv,
      ),
    );
  }

  const activeBadgeLabel = `${activeCount} active${activeCount > 1 ? 's' : ''}`;

  return (
    <div className="app-shell">
      <aside className="sidebar" aria-label="Navigation principale">
        <div className="brand-row">
          <a
            href="#accueil"
            className="brand-logo"
            onClick={(e) => {
              e.preventDefault();
              setActiveTab('accueil');
            }}
          >
            neuille
          </a>
        </div>

        <nav className="nav-list">
          {NAV_ITEMS.map((item) => (
            <button
              key={item.id}
              type="button"
              className={`nav-item ${activeTab === item.id ? 'is-active' : ''}`}
              onClick={() => setActiveTab(item.id)}
            >
              <NavIcon tab={item.id} />
              <span>{item.label}</span>
            </button>
          ))}
        </nav>

        <div className="sidebar-footer">
          <span className="tech-tag">POC React · Vite</span>
        </div>
      </aside>

      <main className="main-area">
        <div className="main-inner">
          <header className="top-header">
            <div>
              {activeTab === 'accueil' && (
                <>
                  <h1 className="hero-title">
                    Moins de tâches.
                    <br />
                    Plus de temps.
                  </h1>
                  <p className="hero-subtitle">
                    Bonjour Alex, tes routines prennent le relais.
                  </p>
                </>
              )}
              {activeTab === 'routines' && (
                <>
                  <h1 className="hero-title">Mes routines</h1>
                  <p className="hero-subtitle">
                    Active, mets en pause ou teste tes automatisations AREA en un clic.
                  </p>
                </>
              )}
              {activeTab === 'explorer' && (
                <>
                  <h1 className="hero-title">Explorer</h1>
                  <p className="hero-subtitle">
                    Des idées prêtes à l&apos;emploi pour automatiser ton quotidien.
                  </p>
                </>
              )}
              {activeTab === 'services' && (
                <>
                  <h1 className="hero-title">Services</h1>
                  <p className="hero-subtitle">
                    Gère les applications reliées à ton espace neuille.
                  </p>
                </>
              )}
            </div>

            <div className="notif-wrapper">
              <button
                type="button"
                className="bell-btn"
                aria-label="Afficher l'activité récente"
                aria-expanded={showNotifications}
                onClick={() => setShowNotifications((open) => !open)}
              >
                <BellIcon />
                <span className="bell-dot" />
              </button>

              {showNotifications && (
                <div className="notif-popover" role="region" aria-label="Notifications récentes">
                  <div className="notif-popover-header">
                    <h3 className="notif-popover-title">Journal d&apos;activité</h3>
                    <span className="status-pill">{activities.length} événements</span>
                  </div>
                  <div className="notif-list">
                    {activities.slice(0, 4).map((act) => (
                      <div key={act.id} className="notif-item">
                        <div className="check-circle" style={{ width: 28, height: 28, marginBottom: 0, flexShrink: 0 }}>
                          <CheckIcon />
                        </div>
                        <div>
                          <p className="notif-item-title">{act.title}</p>
                          <p className="notif-item-meta">
                            {act.timeAgo} · {act.status}
                          </p>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </header>

          {activeTab === 'accueil' && (
            <>
              <section className="cta-banner" aria-label="Création rapide">
                <div>
                  <h2 className="cta-title">Et si ça se faisait tout seul ?</h2>
                  <p className="cta-subtitle">Relie un déclencheur à une action.</p>
                </div>
                <button
                  type="button"
                  className="primary-btn"
                  onClick={() => setShowCreateModal(true)}
                >
                  <PlusIcon />
                  <span>Créer une routine</span>
                </button>
              </section>

              <section className="home-grid" aria-label="Aperçu des routines">
                <div className="section-header-row">
                  <h2 className="section-title">Mes routines</h2>
                  <span className="status-pill">{activeBadgeLabel}</span>
                </div>

                <div className="routines-stack">
                  {homeRoutines.map((routine) => (
                    <article key={routine.id} className="routine-card">
                      <div className="routine-card-left">
                        <div className={`icon-badge ${routine.tone}`}>
                          <RoutineIcon name={routine.icon} />
                        </div>
                        <div>
                          <h3 className="routine-title">{routine.title}</h3>
                          <p className="routine-trigger">{routine.trigger}</p>
                          <div className="routine-action">
                            <span className="routine-action-arrow">
                              <ArrowRightIcon />
                            </span>
                            <span>{routine.action}</span>
                          </div>
                        </div>
                      </div>

                      <div className="routine-controls">
                        <button
                          type="button"
                          role="switch"
                          aria-checked={routine.active}
                          aria-label={`Activer ${routine.title}`}
                          className={`switch-btn ${routine.active ? 'is-on' : ''}`}
                          onClick={() => toggleRoutine(routine.id)}
                        >
                          <span className="switch-thumb" />
                        </button>
                      </div>
                    </article>
                  ))}
                </div>

                <aside className="meanwhile-card" aria-label="Activité récente">
                  <h3 className="meanwhile-title">Pendant ce temps...</h3>
                  <div className="check-circle">
                    <CheckIcon />
                  </div>
                  <p className="meanwhile-event">{latestActivity.title}</p>
                  <p className="meanwhile-meta">
                    {latestActivity.timeAgo} · {latestActivity.status}
                  </p>
                </aside>
              </section>
            </>
          )}

          {activeTab === 'routines' && (
            <section aria-label="Toutes les routines">
              <div className="toolbar-row">
                <div className="filter-pills">
                  <button
                    type="button"
                    className={`filter-pill ${routineFilter === 'all' ? 'is-active' : ''}`}
                    onClick={() => setRoutineFilter('all')}
                  >
                    Toutes ({routines.length})
                  </button>
                  <button
                    type="button"
                    className={`filter-pill ${routineFilter === 'active' ? 'is-active' : ''}`}
                    onClick={() => setRoutineFilter('active')}
                  >
                    Actives ({activeCount})
                  </button>
                  <button
                    type="button"
                    className={`filter-pill ${routineFilter === 'paused' ? 'is-active' : ''}`}
                    onClick={() => setRoutineFilter('paused')}
                  >
                    En pause ({routines.length - activeCount})
                  </button>
                </div>

                <button
                  type="button"
                  className="primary-btn"
                  onClick={() => setShowCreateModal(true)}
                >
                  <PlusIcon />
                  <span>Créer une routine</span>
                </button>
              </div>

              <div className="routines-stack">
                {filteredRoutines.map((routine) => (
                  <article key={routine.id} className="routine-card">
                    <div className="routine-card-left">
                      <div className={`icon-badge ${routine.tone}`}>
                        <RoutineIcon name={routine.icon} />
                      </div>
                      <div>
                        <h3 className="routine-title">{routine.title}</h3>
                        <p className="routine-trigger">{routine.trigger}</p>
                        <div className="routine-action">
                          <span className="routine-action-arrow">
                            <ArrowRightIcon />
                          </span>
                          <span>{routine.action}</span>
                        </div>
                      </div>
                    </div>

                    <div className="routine-controls">
                      <button
                        type="button"
                        className="ghost-btn"
                        onClick={() => simulateRoutine(routine)}
                      >
                        Simuler
                      </button>
                      <button
                        type="button"
                        role="switch"
                        aria-checked={routine.active}
                        aria-label={`Activer ${routine.title}`}
                        className={`switch-btn ${routine.active ? 'is-on' : ''}`}
                        onClick={() => toggleRoutine(routine.id)}
                      >
                        <span className="switch-thumb" />
                      </button>
                    </div>
                  </article>
                ))}
              </div>
            </section>
          )}

          {activeTab === 'explorer' && (
            <section aria-label="Catalogue de modèles">
              <div className="toolbar-row">
                <div className="filter-pills">
                  {['Tous', 'Maison', 'Productivité', 'Tech'].map((cat) => (
                    <button
                      key={cat}
                      type="button"
                      className={`filter-pill ${categoryFilter === cat ? 'is-active' : ''}`}
                      onClick={() => setCategoryFilter(cat)}
                    >
                      {cat}
                    </button>
                  ))}
                </div>
              </div>

              <div className="cards-grid">
                {filteredTemplates.map((tpl) => (
                  <article key={tpl.id} className="catalog-card">
                    <div className="catalog-card-top">
                      <div className="catalog-header">
                        <div className={`icon-badge ${tpl.tone}`}>
                          <RoutineIcon name={tpl.icon} />
                        </div>
                        <span className="category-chip">{tpl.category}</span>
                      </div>
                      <div>
                        <h3 className="routine-title">{tpl.title}</h3>
                        <p className="routine-trigger">{tpl.trigger}</p>
                        <div className="routine-action">
                          <span className="routine-action-arrow">
                            <ArrowRightIcon />
                          </span>
                          <span>{tpl.action}</span>
                        </div>
                      </div>
                    </div>
                    <button
                      type="button"
                      className="secondary-btn"
                      onClick={() => adoptTemplate(tpl)}
                    >
                      Utiliser ce modèle
                    </button>
                  </article>
                ))}
              </div>
            </section>
          )}

          {activeTab === 'services' && (
            <section aria-label="Services connectés">
              <div className="cards-grid">
                {services.map((srv) => (
                  <article key={srv.id} className="catalog-card">
                    <div className="catalog-card-top">
                      <div className="catalog-header">
                        <div className={`icon-badge ${srv.tone}`}>
                          <RoutineIcon name={srv.icon} />
                        </div>
                        <span
                          className={
                            srv.connected ? 'status-pill' : 'category-chip'
                          }
                        >
                          {srv.connected ? 'Connecté' : 'Disponible'}
                        </span>
                      </div>
                      <div>
                        <h3 className="routine-title">{srv.name}</h3>
                        <p className="routine-trigger">{srv.description}</p>
                        <p className="service-meta">{srv.account}</p>
                      </div>
                    </div>
                    <button
                      type="button"
                      className={`secondary-btn ${srv.connected ? 'is-connected' : ''}`}
                      onClick={() => toggleService(srv.id)}
                    >
                      {srv.connected ? 'Déconnecter' : 'Connecter le service'}
                    </button>
                  </article>
                ))}
              </div>
            </section>
          )}
        </div>
      </main>

      {showCreateModal && (
        <div
          className="modal-backdrop"
          role="dialog"
          aria-modal="true"
          aria-labelledby="modal-routine-title"
        >
          <div className="modal-card">
            <div className="modal-header">
              <h2 id="modal-routine-title" className="modal-title">
                Nouvelle routine
              </h2>
              <button
                type="button"
                className="close-btn"
                aria-label="Fermer"
                onClick={() => setShowCreateModal(false)}
              >
                ×
              </button>
            </div>

            <form onSubmit={handleCreateRoutine}>
              <div className="form-group">
                <label className="form-label" htmlFor="r-title">
                  Nom de la routine
                </label>
                <input
                  id="r-title"
                  className="form-input"
                  placeholder="Ex. Sauvegarde photo automatique"
                  value={newTitle}
                  onChange={(e) => setNewTitle(e.target.value)}
                  required
                />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="r-trigger">
                  Déclencheur (Action)
                </label>
                <input
                  id="r-trigger"
                  className="form-input"
                  value={newTrigger}
                  onChange={(e) => setNewTrigger(e.target.value)}
                  required
                />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="r-action">
                  Réaction associée
                </label>
                <input
                  id="r-action"
                  className="form-input"
                  value={newAction}
                  onChange={(e) => setNewAction(e.target.value)}
                  required
                />
              </div>

              <div className="form-group">
                <label className="form-label" htmlFor="r-style">
                  Ambiance d&apos;icône
                </label>
                <select
                  id="r-style"
                  className="form-select"
                  value={`${newTone}:${newIcon}`}
                  onChange={(e) => {
                    const [tone, icon] = e.target.value.split(':') as [
                      BadgeTone,
                      IconName,
                    ];
                    setNewTone(tone);
                    setNewIcon(icon);
                  }}
                >
                  <option value="lavender:sparkles">Lavande · Automatisation</option>
                  <option value="peach:pin">Pêche · Lieu & Maison</option>
                  <option value="lavender:mail">Lavande · Courrier</option>
                  <option value="sky:cloud">Ciel · Météo</option>
                  <option value="sage:music">Sauge · Média</option>
                </select>
              </div>

              <div className="modal-actions">
                <button
                  type="button"
                  className="ghost-btn"
                  onClick={() => setShowCreateModal(false)}
                >
                  Annuler
                </button>
                <button
                  type="submit"
                  className="primary-btn"
                  style={{ minWidth: 160, padding: '11px 20px' }}
                >
                  Activer la routine
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
