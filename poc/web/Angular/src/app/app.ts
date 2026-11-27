import { Component, computed, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { IconComponent } from './icon.component';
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
} from './mock-data';

@Component({
  selector: 'app-root',
  imports: [FormsModule, IconComponent],
  templateUrl: './app.html',
  styleUrl: './app.css',
})
export class App {
  protected readonly navItems: { id: NavTab; label: string }[] = [
    { id: 'accueil', label: 'Accueil' },
    { id: 'routines', label: 'Routines' },
    { id: 'explorer', label: 'Explorer' },
    { id: 'services', label: 'Services' },
  ];

  protected readonly categories = ['Tous', 'Maison', 'Productivité', 'Tech'];

  protected readonly activeTab = signal<NavTab>('accueil');
  protected readonly routines = signal<Routine[]>(structuredClone(INITIAL_ROUTINES));
  protected readonly activities = signal<ActivityEvent[]>(
    structuredClone(INITIAL_ACTIVITIES),
  );
  protected readonly services = signal<ServiceIntegration[]>(
    structuredClone(INITIAL_SERVICES),
  );

  protected readonly routineFilter = signal<'all' | 'active' | 'paused'>('all');
  protected readonly categoryFilter = signal<string>('Tous');
  protected readonly showNotifications = signal(false);
  protected readonly showCreateModal = signal(false);

  protected newTitle = '';
  protected newTrigger = 'Quand un fichier est déposé dans Drive';
  protected newAction = 'Envoyer une confirmation sur Discord';
  protected stylePreset = 'lavender:sparkles';

  protected readonly activeCount = computed(
    () => this.routines().filter((r) => r.active).length,
  );

  protected readonly pausedCount = computed(
    () => this.routines().length - this.activeCount(),
  );

  protected readonly activeBadgeLabel = computed(() => {
    const count = this.activeCount();
    return `${count} active${count > 1 ? 's' : ''}`;
  });

  protected readonly homeRoutines = computed(() =>
    this.routines().filter((r) => r.pinnedHome || r.active),
  );

  protected readonly filteredRoutines = computed(() => {
    const filter = this.routineFilter();
    const list = this.routines();
    if (filter === 'active') return list.filter((r) => r.active);
    if (filter === 'paused') return list.filter((r) => !r.active);
    return list;
  });

  protected readonly filteredTemplates = computed(() => {
    const category = this.categoryFilter();
    if (category === 'Tous') return ROUTINE_TEMPLATES;
    return ROUTINE_TEMPLATES.filter((tpl) => tpl.category === category);
  });

  protected readonly latestActivity = computed(() => this.activities()[0]);
  protected readonly recentActivities = computed(() =>
    this.activities().slice(0, 4),
  );

  protected setTab(tab: NavTab, event?: Event): void {
    event?.preventDefault();
    this.activeTab.set(tab);
  }

  protected toggleRoutine(id: string): void {
    this.routines.update((list) =>
      list.map((r) => (r.id === id ? { ...r, active: !r.active } : r)),
    );
  }

  protected simulateRoutine(routine: Routine): void {
    this.activities.update((list) => [
      {
        id: `act-${Date.now()}`,
        title: routine.lastSummary || routine.action,
        timeAgo: "À l'instant",
        status: "Tout s'est bien passé",
      },
      ...list,
    ]);
  }

  protected createRoutine(): void {
    const [tone, icon] = this.stylePreset.split(':') as [BadgeTone, IconName];
    const cleanTitle = this.newTitle.trim() || 'Nouvelle routine automatique';
    const created: Routine = {
      id: `r-${Date.now()}`,
      title: cleanTitle,
      trigger: this.newTrigger.trim(),
      action: this.newAction.trim(),
      icon,
      tone,
      active: true,
      pinnedHome: true,
      lastSummary: this.newAction.trim(),
    };
    this.routines.update((list) => [created, ...list]);
    this.activities.update((list) => [
      {
        id: `act-${Date.now()}`,
        title: `Routine « ${cleanTitle} » activée`,
        timeAgo: "À l'instant",
        status: "Tout s'est bien passé",
      },
      ...list,
    ]);
    this.newTitle = '';
    this.showCreateModal.set(false);
  }

  protected adoptTemplate(tpl: RoutineTemplate): void {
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
    this.routines.update((list) => [created, ...list]);
    this.activities.update((list) => [
      {
        id: `act-${Date.now()}`,
        title: `Modèle « ${tpl.title} » ajouté`,
        timeAgo: "À l'instant",
        status: "Tout s'est bien passé",
      },
      ...list,
    ]);
    this.activeTab.set('accueil');
  }

  protected toggleService(id: string): void {
    this.services.update((list) =>
      list.map((s) =>
        s.id === id
          ? {
              ...s,
              connected: !s.connected,
              account: !s.connected ? 'alex@neuille.app' : 'Non connecté',
            }
          : s,
      ),
    );
  }
}
