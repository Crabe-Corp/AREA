<script lang="ts">
  import Icon from './lib/Icon.svelte';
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
  } from './lib/mockData';

  const navItems: { id: NavTab; label: string }[] = [
    { id: 'accueil', label: 'Accueil' },
    { id: 'routines', label: 'Routines' },
    { id: 'explorer', label: 'Explorer' },
    { id: 'services', label: 'Services' },
  ];

  let activeTab = $state<NavTab>('accueil');
  let routines = $state<Routine[]>(structuredClone(INITIAL_ROUTINES));
  let activities = $state<ActivityEvent[]>(structuredClone(INITIAL_ACTIVITIES));
  let services = $state<ServiceIntegration[]>(structuredClone(INITIAL_SERVICES));
  let routineFilter = $state<'all' | 'active' | 'paused'>('all');
  let categoryFilter = $state<string>('Tous');
  let showNotifications = $state(false);
  let showCreateModal = $state(false);

  let newTitle = $state('');
  let newTrigger = $state('Quand un fichier est déposé dans Drive');
  let newAction = $state('Envoyer une confirmation sur Discord');
  let stylePreset = $state('lavender:sparkles');

  const activeCount = $derived(routines.filter((r) => r.active).length);
  const activeBadgeLabel = $derived(
    `${activeCount} active${activeCount > 1 ? 's' : ''}`,
  );
  const homeRoutines = $derived(
    routines.filter((r) => r.pinnedHome || r.active),
  );
  const filteredRoutines = $derived(
    routineFilter === 'active'
      ? routines.filter((r) => r.active)
      : routineFilter === 'paused'
        ? routines.filter((r) => !r.active)
        : routines,
  );
  const filteredTemplates = $derived(
    categoryFilter === 'Tous'
      ? ROUTINE_TEMPLATES
      : ROUTINE_TEMPLATES.filter((t) => t.category === categoryFilter),
  );
  const latestActivity = $derived(activities[0]);

  function toggleRoutine(id: string) {
    routines = routines.map((r) =>
      r.id === id ? { ...r, active: !r.active } : r,
    );
  }

  function simulateRoutine(routine: Routine) {
    activities = [
      {
        id: `act-${Date.now()}`,
        title: routine.lastSummary || routine.action,
        timeAgo: "À l'instant",
        status: "Tout s'est bien passé",
      },
      ...activities,
    ];
  }

  function handleCreateRoutine(event: SubmitEvent) {
    event.preventDefault();
    const [tone, icon] = stylePreset.split(':') as [BadgeTone, IconName];
    const cleanTitle = newTitle.trim() || 'Nouvelle routine automatique';
    const created: Routine = {
      id: `r-${Date.now()}`,
      title: cleanTitle,
      trigger: newTrigger.trim(),
      action: newAction.trim(),
      icon,
      tone,
      active: true,
      pinnedHome: true,
      lastSummary: newAction.trim(),
    };
    routines = [created, ...routines];
    activities = [
      {
        id: `act-${Date.now()}`,
        title: `Routine « ${cleanTitle} » activée`,
        timeAgo: "À l'instant",
        status: "Tout s'est bien passé",
      },
      ...activities,
    ];
    newTitle = '';
    showCreateModal = false;
  }

  function adoptTemplate(tpl: RoutineTemplate) {
    const created: Routine = {
      id: `r-${Date.now()}`,
      title: tpl.title,
      trigger: tpl.trigger,
      action: tpl.action,
      icon: tpl.icon,
      tone: tpl.tone,
      active: true,
      pinnedHome: true,
      lastSummary: tpl.action,
    };
    routines = [created, ...routines];
    activities = [
      {
        id: `act-${Date.now()}`,
        title: `Modèle « ${tpl.title} » ajouté`,
        timeAgo: "À l'instant",
        status: "Tout s'est bien passé",
      },
      ...activities,
    ];
    activeTab = 'accueil';
  }

  function toggleService(id: string) {
    services = services.map((s) =>
      s.id === id
        ? {
            ...s,
            connected: !s.connected,
            account: !s.connected ? 'alex@neuille.app' : 'Non connecté',
          }
        : s,
    );
  }
</script>

<div class="app-shell">
  <aside class="sidebar" aria-label="Navigation principale">
    <div class="brand-row">
      <a
        href="#accueil"
        class="brand-logo"
        onclick={(e) => {
          e.preventDefault();
          activeTab = 'accueil';
        }}
      >
        neuille
      </a>
    </div>

    <nav class="nav-list">
      {#each navItems as item (item.id)}
        <button
          type="button"
          class="nav-item"
          class:is-active={activeTab === item.id}
          onclick={() => (activeTab = item.id)}
        >
          <Icon name={item.id} />
          <span>{item.label}</span>
        </button>
      {/each}
    </nav>

    <div class="sidebar-footer">
      <span class="tech-tag">POC Svelte 5 · Vite</span>
    </div>
  </aside>

  <main class="main-area">
    <div class="main-inner">
      <header class="top-header">
        <div>
          {#if activeTab === 'accueil'}
            <h1 class="hero-title">
              Moins de tâches.<br />Plus de temps.
            </h1>
            <p class="hero-subtitle">
              Bonjour Alex, tes routines prennent le relais.
            </p>
          {:else if activeTab === 'routines'}
            <h1 class="hero-title">Mes routines</h1>
            <p class="hero-subtitle">
              Active, mets en pause ou teste tes automatisations AREA en un clic.
            </p>
          {:else if activeTab === 'explorer'}
            <h1 class="hero-title">Explorer</h1>
            <p class="hero-subtitle">
              Des idées prêtes à l'emploi pour automatiser ton quotidien.
            </p>
          {:else}
            <h1 class="hero-title">Services</h1>
            <p class="hero-subtitle">
              Gère les applications reliées à ton espace neuille.
            </p>
          {/if}
        </div>

        <div class="notif-wrapper">
          <button
            type="button"
            class="bell-btn"
            aria-label="Afficher l'activité récente"
            aria-expanded={showNotifications}
            onclick={() => (showNotifications = !showNotifications)}
          >
            <Icon name="bell" />
            <span class="bell-dot"></span>
          </button>

          {#if showNotifications}
            <div class="notif-popover" role="region" aria-label="Notifications récentes">
              <div class="notif-popover-header">
                <h3 class="notif-popover-title">Journal d'activité</h3>
                <span class="status-pill">{activities.length} événements</span>
              </div>
              <div class="notif-list">
                {#each activities.slice(0, 4) as act (act.id)}
                  <div class="notif-item">
                    <div class="check-circle" style="width: 28px; height: 28px; margin-bottom: 0; flex-shrink: 0;">
                      <Icon name="check" />
                    </div>
                    <div>
                      <p class="notif-item-title">{act.title}</p>
                      <p class="notif-item-meta">{act.timeAgo} · {act.status}</p>
                    </div>
                  </div>
                {/each}
              </div>
            </div>
          {/if}
        </div>
      </header>

      {#if activeTab === 'accueil'}
        <section class="cta-banner" aria-label="Création rapide">
          <div>
            <h2 class="cta-title">Et si ça se faisait tout seul ?</h2>
            <p class="cta-subtitle">Relie un déclencheur à une action.</p>
          </div>
          <button
            type="button"
            class="primary-btn"
            onclick={() => (showCreateModal = true)}
          >
            <Icon name="plus" />
            <span>Créer une routine</span>
          </button>
        </section>

        <section class="home-grid" aria-label="Aperçu des routines">
          <div class="section-header-row">
            <h2 class="section-title">Mes routines</h2>
            <span class="status-pill">{activeBadgeLabel}</span>
          </div>

          <div class="routines-stack">
            {#each homeRoutines as routine (routine.id)}
              <article class="routine-card">
                <div class="routine-card-left">
                  <div class={`icon-badge ${routine.tone}`}>
                    <Icon name={routine.icon} />
                  </div>
                  <div>
                    <h3 class="routine-title">{routine.title}</h3>
                    <p class="routine-trigger">{routine.trigger}</p>
                    <div class="routine-action">
                      <span class="routine-action-arrow">
                        <Icon name="arrow" />
                      </span>
                      <span>{routine.action}</span>
                    </div>
                  </div>
                </div>

                <div class="routine-controls">
                  <button
                    type="button"
                    role="switch"
                    aria-checked={routine.active}
                    aria-label={`Activer ${routine.title}`}
                    class="switch-btn"
                    class:is-on={routine.active}
                    onclick={() => toggleRoutine(routine.id)}
                  >
                    <span class="switch-thumb"></span>
                  </button>
                </div>
              </article>
            {/each}
          </div>

          <aside class="meanwhile-card" aria-label="Activité récente">
            <h3 class="meanwhile-title">Pendant ce temps...</h3>
            <div class="check-circle">
              <Icon name="check" />
            </div>
            <p class="meanwhile-event">{latestActivity.title}</p>
            <p class="meanwhile-meta">
              {latestActivity.timeAgo} · {latestActivity.status}
            </p>
          </aside>
        </section>
      {:else if activeTab === 'routines'}
        <section aria-label="Toutes les routines">
          <div class="toolbar-row">
            <div class="filter-pills">
              <button
                type="button"
                class="filter-pill"
                class:is-active={routineFilter === 'all'}
                onclick={() => (routineFilter = 'all')}
              >
                Toutes ({routines.length})
              </button>
              <button
                type="button"
                class="filter-pill"
                class:is-active={routineFilter === 'active'}
                onclick={() => (routineFilter = 'active')}
              >
                Actives ({activeCount})
              </button>
              <button
                type="button"
                class="filter-pill"
                class:is-active={routineFilter === 'paused'}
                onclick={() => (routineFilter = 'paused')}
              >
                En pause ({routines.length - activeCount})
              </button>
            </div>

            <button
              type="button"
              class="primary-btn"
              onclick={() => (showCreateModal = true)}
            >
              <Icon name="plus" />
              <span>Créer une routine</span>
            </button>
          </div>

          <div class="routines-stack">
            {#each filteredRoutines as routine (routine.id)}
              <article class="routine-card">
                <div class="routine-card-left">
                  <div class={`icon-badge ${routine.tone}`}>
                    <Icon name={routine.icon} />
                  </div>
                  <div>
                    <h3 class="routine-title">{routine.title}</h3>
                    <p class="routine-trigger">{routine.trigger}</p>
                    <div class="routine-action">
                      <span class="routine-action-arrow">
                        <Icon name="arrow" />
                      </span>
                      <span>{routine.action}</span>
                    </div>
                  </div>
                </div>

                <div class="routine-controls">
                  <button
                    type="button"
                    class="ghost-btn"
                    onclick={() => simulateRoutine(routine)}
                  >
                    Simuler
                  </button>
                  <button
                    type="button"
                    role="switch"
                    aria-checked={routine.active}
                    aria-label={`Activer ${routine.title}`}
                    class="switch-btn"
                    class:is-on={routine.active}
                    onclick={() => toggleRoutine(routine.id)}
                  >
                    <span class="switch-thumb"></span>
                  </button>
                </div>
              </article>
            {/each}
          </div>
        </section>
      {:else if activeTab === 'explorer'}
        <section aria-label="Catalogue de modèles">
          <div class="toolbar-row">
            <div class="filter-pills">
              {#each ['Tous', 'Maison', 'Productivité', 'Tech'] as cat (cat)}
                <button
                  type="button"
                  class="filter-pill"
                  class:is-active={categoryFilter === cat}
                  onclick={() => (categoryFilter = cat)}
                >
                  {cat}
                </button>
              {/each}
            </div>
          </div>

          <div class="cards-grid">
            {#each filteredTemplates as tpl (tpl.id)}
              <article class="catalog-card">
                <div class="catalog-card-top">
                  <div class="catalog-header">
                    <div class={`icon-badge ${tpl.tone}`}>
                      <Icon name={tpl.icon} />
                    </div>
                    <span class="category-chip">{tpl.category}</span>
                  </div>
                  <div>
                    <h3 class="routine-title">{tpl.title}</h3>
                    <p class="routine-trigger">{tpl.trigger}</p>
                    <div class="routine-action">
                      <span class="routine-action-arrow">
                        <Icon name="arrow" />
                      </span>
                      <span>{tpl.action}</span>
                    </div>
                  </div>
                </div>
                <button
                  type="button"
                  class="secondary-btn"
                  onclick={() => adoptTemplate(tpl)}
                >
                  Utiliser ce modèle
                </button>
              </article>
            {/each}
          </div>
        </section>
      {:else}
        <section aria-label="Services connectés">
          <div class="cards-grid">
            {#each services as srv (srv.id)}
              <article class="catalog-card">
                <div class="catalog-card-top">
                  <div class="catalog-header">
                    <div class={`icon-badge ${srv.tone}`}>
                      <Icon name={srv.icon} />
                    </div>
                    <span class={srv.connected ? 'status-pill' : 'category-chip'}>
                      {srv.connected ? 'Connecté' : 'Disponible'}
                    </span>
                  </div>
                  <div>
                    <h3 class="routine-title">{srv.name}</h3>
                    <p class="routine-trigger">{srv.description}</p>
                    <p class="service-meta">{srv.account}</p>
                  </div>
                </div>
                <button
                  type="button"
                  class="secondary-btn"
                  class:is-connected={srv.connected}
                  onclick={() => toggleService(srv.id)}
                >
                  {srv.connected ? 'Déconnecter' : 'Connecter le service'}
                </button>
              </article>
            {/each}
          </div>
        </section>
      {/if}
    </div>
  </main>

  {#if showCreateModal}
    <div
      class="modal-backdrop"
      role="dialog"
      aria-modal="true"
      aria-labelledby="svelte-modal-title"
    >
      <div class="modal-card">
        <div class="modal-header">
          <h2 id="svelte-modal-title" class="modal-title">Nouvelle routine</h2>
          <button
            type="button"
            class="close-btn"
            aria-label="Fermer"
            onclick={() => (showCreateModal = false)}
          >
            ×
          </button>
        </div>

        <form onsubmit={handleCreateRoutine}>
          <div class="form-group">
            <label class="form-label" for="sv-title">Nom de la routine</label>
            <input
              id="sv-title"
              class="form-input"
              placeholder="Ex. Sauvegarde photo automatique"
              bind:value={newTitle}
              required
            />
          </div>

          <div class="form-group">
            <label class="form-label" for="sv-trigger">Déclencheur (Action)</label>
            <input
              id="sv-trigger"
              class="form-input"
              bind:value={newTrigger}
              required
            />
          </div>

          <div class="form-group">
            <label class="form-label" for="sv-action">Réaction associée</label>
            <input
              id="sv-action"
              class="form-input"
              bind:value={newAction}
              required
            />
          </div>

          <div class="form-group">
            <label class="form-label" for="sv-style">Ambiance d'icône</label>
            <select id="sv-style" class="form-select" bind:value={stylePreset}>
              <option value="lavender:sparkles">Lavande · Automatisation</option>
              <option value="peach:pin">Pêche · Lieu & Maison</option>
              <option value="lavender:mail">Lavande · Courrier</option>
              <option value="sky:cloud">Ciel · Météo</option>
              <option value="sage:music">Sauge · Média</option>
            </select>
          </div>

          <div class="modal-actions">
            <button
              type="button"
              class="ghost-btn"
              onclick={() => (showCreateModal = false)}
            >
              Annuler
            </button>
            <button
              type="submit"
              class="primary-btn"
              style="min-width: 160px; padding: 11px 20px;"
            >
              Activer la routine
            </button>
          </div>
        </form>
      </div>
    </div>
  {/if}
</div>
