import type {
  ExecutionLogResponse,
  ServiceConnectionStatus,
  ServiceIconName,
  ServiceItem,
  UserProfileResponse,
  WorkflowResponse,
  WorkflowTemplate,
} from '../types/api';

export const DEFAULT_USER: UserProfileResponse = {
  id: '00000000-0000-4000-8000-000000000001',
  name: 'Alex',
  email: 'alex@solar.epitech.eu',
  role: 'user',
  locale: 'fr',
  is_verified: true,
  created_at: '2026-12-01T09:00:00Z',
};

export const FALLBACK_SERVICE_CATALOG: ServiceItem[] = [
  {
    name: 'github',
    displayName: 'GitHub',
    actions: [
      {
        name: 'pull_request_opened',
        description: "Quand une Pull Request est ouverte sur un dépôt",
        outputFields: ['repo', 'number', 'title', 'author', 'branch', 'url'],
      },
      {
        name: 'issue_created',
        description: 'Quand une nouvelle issue est créée',
        outputFields: ['repo', 'number', 'title', 'author', 'branch', 'url'],
      },
    ],
    reactions: [
      {
        name: 'create_issue',
        description: 'Créer une issue GitHub',
        defaultConfig: { repo: 'Crabe-Corp/Solar', title: 'Suivi : {{ trigger.title }}' },
      },
      {
        name: 'comment_pr_or_issue',
        description: 'Ajouter un commentaire sur la PR ou issue',
        defaultConfig: { body: 'Pris en charge automatiquement pour {{ trigger.author }}' },
      },
    ],
  },
  {
    name: 'google',
    displayName: 'Google Workspace',
    actions: [
      {
        name: 'new_email',
        description: 'Quand un nouvel e-mail arrive dans Gmail',
        outputFields: ['message_id', 'from', 'subject', 'snippet', 'received_at'],
      },
    ],
    reactions: [
      {
        name: 'send_email',
        description: 'Envoyer un e-mail récapitulatif',
        defaultConfig: {
          to: 'compta@solar.epitech.eu',
          subject: 'Archive : {{ trigger.subject }}',
        },
      },
      {
        name: 'create_event',
        description: 'Créer un événement Google Calendar',
        defaultConfig: { title: 'Revue : {{ trigger.subject }}', duration_min: '30' },
      },
    ],
  },
  {
    name: 'discord',
    displayName: 'Discord',
    actions: [
      {
        name: 'new_message',
        description: 'Quand un message est publié dans un salon',
        outputFields: ['message_id', 'content', 'author', 'channel_id', 'created_at'],
      },
    ],
    reactions: [
      {
        name: 'send_message',
        description: 'Publier un message dans un salon Discord',
        defaultConfig: {
          channel_id: '#releases',
          content: 'Nouvelle activité : {{ trigger.title }} ({{ trigger.url }})',
        },
      },
    ],
  },
  {
    name: 'notion',
    displayName: 'Notion',
    actions: [
      {
        name: 'new_database_item',
        description: "Quand une entrée est ajoutée dans une base Notion",
        outputFields: ['page_id', 'title', 'status', 'url', 'created_at'],
      },
    ],
    reactions: [
      {
        name: 'create_database_item',
        description: 'Créer une fiche dans une base Notion',
        defaultConfig: {
          database: 'Factures & Suivi',
          title: '{{ trigger.subject }}',
        },
      },
    ],
  },
  {
    name: 'jenkins',
    displayName: 'Jenkins CI',
    actions: [
      {
        name: 'build_finished',
        description: 'Quand un job Jenkins se termine',
        outputFields: ['job', 'build_number', 'status', 'duration', 'url'],
      },
      {
        name: 'deployment_started',
        description: 'Quand un déploiement démarre',
        outputFields: ['job', 'build_number', 'status', 'url'],
      },
    ],
    reactions: [
      {
        name: 'trigger_job',
        description: 'Déclencher un pipeline Jenkins',
        defaultConfig: { job: 'solar-staging-deploy', branch: '{{ trigger.branch }}' },
      },
    ],
  },
];

export const INITIAL_SERVICES: ServiceConnectionStatus[] = [
  {
    service: 'google',
    display_name: 'Google Workspace',
    auth_type: 'oauth2',
    connected: true,
    scopes: ['gmail.readonly', 'gmail.send', 'calendar.events'],
    expires_at: '2026-12-10T18:00:00Z',
    description: 'Détection de factures Gmail, envoi automatique et agenda Calendar.',
    account_hint: 'alex@solar.epitech.eu',
  },
  {
    service: 'github',
    display_name: 'GitHub',
    auth_type: 'oauth2',
    connected: true,
    scopes: ['repo', 'read:org', ' issues:write'],
    expires_at: '2026-12-15T12:00:00Z',
    description: 'Webhooks Pull Requests, issues et commentaires automatisés.',
    account_hint: '@alex-epitech',
  },
  {
    service: 'discord',
    display_name: 'Discord',
    auth_type: 'bot_token',
    connected: true,
    scopes: ['messages.read', 'chat:write'],
    expires_at: null,
    description: "Notifications d'équipe temps réel et écoute de salons dédiés.",
    account_hint: 'Serveur Solar · #ops',
  },
  {
    service: 'notion',
    display_name: 'Notion',
    auth_type: 'oauth2',
    connected: true,
    scopes: ['databases:read', 'pages:write'],
    expires_at: '2026-12-20T08:00:00Z',
    description: 'Archivage structuré de factures, tickets et notes projet.',
    account_hint: 'Workspace Crabe-Corp',
  },
  {
    service: 'jenkins',
    display_name: 'Jenkins CI',
    auth_type: 'api_token',
    connected: false,
    scopes: ['job:build', 'job:read'],
    expires_at: null,
    description: 'Surveillance des builds CI/CD et déclenchement de jobs à distance.',
    account_hint: 'Non connecté',
  },
];

export const INITIAL_WORKFLOWS: WorkflowResponse[] = [
  {
    id: '10000000-0000-4000-8000-000000000101',
    user_id: DEFAULT_USER.id,
    name: 'Factures bien rangées',
    description: 'Archive chaque facture reçue par mail dans Notion et confirme par e-mail.',
    enabled: true,
    pinnedHome: true,
    trigger: {
      service: 'google',
      action: 'new_email',
      config: { query: 'facture OR reçu' },
    },
    condition: {
      field: 'trigger.subject',
      operator: 'contains',
      value: 'Facture',
    },
    reactions: [
      {
        service: 'notion',
        reaction: 'create_database_item',
        config: { database: 'Comptabilité 2026', title: '{{ trigger.subject }}' },
      },
    ],
    created_at: '2026-12-01T10:15:00Z',
    updated_at: '2026-12-03T09:30:00Z',
  },
  {
    id: '10000000-0000-4000-8000-000000000102',
    user_id: DEFAULT_USER.id,
    name: "Veille d'équipe GitHub",
    description: 'Annonce les nouvelles Pull Requests sur Discord et lance le build.',
    enabled: true,
    pinnedHome: true,
    trigger: {
      service: 'github',
      action: 'pull_request_opened',
      config: { repo: 'Crabe-Corp/Solar' },
    },
    condition: null,
    reactions: [
      {
        service: 'discord',
        reaction: 'send_message',
        config: {
          channel_id: '#revues-pr',
          content: 'PR #{{ trigger.number }} ouverte par {{ trigger.author }} : {{ trigger.title }}',
        },
      },
    ],
    created_at: '2026-12-01T14:00:00Z',
    updated_at: '2026-12-03T11:10:00Z',
  },
  {
    id: '10000000-0000-4000-8000-000000000103',
    user_id: DEFAULT_USER.id,
    name: 'Alerte pipeline Jenkins en échec',
    description: 'Ouvre un ticket GitHub et alerte Discord si un build principal échoue.',
    enabled: false,
    pinnedHome: false,
    trigger: {
      service: 'jenkins',
      action: 'build_finished',
      config: { job: 'solar-main-ci' },
    },
    condition: {
      field: 'trigger.status',
      operator: 'eq',
      value: 'FAILURE',
    },
    reactions: [
      {
        service: 'github',
        reaction: 'create_issue',
        config: {
          repo: 'Crabe-Corp/Solar',
          title: 'CI en échec sur {{ trigger.job }} (#{{ trigger.build_number }})',
        },
      },
      {
        service: 'discord',
        reaction: 'send_message',
        config: {
          channel_id: '#alertes-ci',
          content: 'Build #{{ trigger.build_number }} en erreur : {{ trigger.url }}',
        },
      },
    ],
    created_at: '2026-12-02T08:45:00Z',
    updated_at: '2026-12-02T16:20:00Z',
  },
];

export const INITIAL_LOGS: ExecutionLogResponse[] = [
  {
    id: 501,
    area_id: '10000000-0000-4000-8000-000000000101',
    area_name: 'Factures bien rangées',
    summary: 'Fiche Notion créée depuis « Facture OVH Décembre »',
    status: 'success',
    steps_count: 2,
    trigger_payload: { subject: 'Facture OVH Décembre', from: 'billing@ovh.com' },
    step_results: [{ step: 'notion.create_database_item', ok: true }],
    error_message: null,
    duration_ms: 142,
    executed_at: 'Il y a 12 min',
  },
  {
    id: 500,
    area_id: '10000000-0000-4000-8000-000000000102',
    area_name: "Veille d'équipe GitHub",
    summary: 'PR #11 partagée dans #revues-pr',
    status: 'success',
    steps_count: 1,
    trigger_payload: { number: 11, title: 'MVP-06 PostgreSQL schema', author: 'joseph' },
    step_results: [{ step: 'discord.send_message', ok: true }],
    error_message: null,
    duration_ms: 98,
    executed_at: 'Il y a 47 min',
  },
  {
    id: 499,
    area_id: '10000000-0000-4000-8000-000000000103',
    area_name: 'Alerte pipeline Jenkins en échec',
    summary: 'Jeton Jenkins expiré lors de la vérification du job',
    status: 'failed',
    steps_count: 0,
    trigger_payload: { job: 'solar-main-ci', build_number: 84 },
    step_results: [],
    error_message: 'HTTP 401 sur le connecteur Jenkins CI',
    duration_ms: 310,
    executed_at: 'Hier à 19h42',
  },
];

export const WORKFLOW_TEMPLATES: WorkflowTemplate[] = [
  {
    id: 'tpl-pr-deploy',
    category: 'Tech & DevOps',
    name: 'Pré-déploiement automatique sur PR',
    description: 'Lance un job Jenkins dès qu’une Pull Request est ouverte et publie le suivi.',
    trigger: {
      service: 'github',
      action: 'pull_request_opened',
      config: { repo: 'Crabe-Corp/Solar' },
    },
    condition: null,
    reactions: [
      {
        service: 'jenkins',
        reaction: 'trigger_job',
        config: { job: 'solar-preview-env', branch: '{{ trigger.branch }}' },
      },
      {
        service: 'github',
        reaction: 'comment_pr_or_issue',
        config: { body: 'Environnement de preview lancé pour {{ trigger.branch }}.' },
      },
    ],
  },
  {
    id: 'tpl-mail-calendar',
    category: 'Productivité',
    name: 'Rendez-vous client depuis Gmail',
    description: 'Planifie un créneau Calendar lorsqu’un mail contient « Réunion ».',
    trigger: {
      service: 'google',
      action: 'new_email',
      config: { query: 'Réunion' },
    },
    condition: {
      field: 'trigger.subject',
      operator: 'contains',
      value: 'Réunion',
    },
    reactions: [
      {
        service: 'google',
        reaction: 'create_event',
        config: { title: 'Suivi : {{ trigger.subject }}', duration_min: '30' },
      },
    ],
  },
  {
    id: 'tpl-notion-discord',
    category: 'Communication',
    name: 'Annonce de spécification Notion',
    description: 'Publie dans Discord chaque nouvelle fiche validée dans Notion.',
    trigger: {
      service: 'notion',
      action: 'new_database_item',
      config: { database: 'Roadmap Solar' },
    },
    condition: {
      field: 'trigger.status',
      operator: 'eq',
      value: 'Ready',
    },
    reactions: [
      {
        service: 'discord',
        reaction: 'send_message',
        config: {
          channel_id: '#produit',
          content: 'Nouvelle spec prête : {{ trigger.title }} ({{ trigger.url }})',
        },
      },
    ],
  },
  {
    id: 'tpl-discord-issue',
    category: 'Tech & DevOps',
    name: 'Bug report Discord vers GitHub',
    description: 'Transforme un message tagué [BUG] sur Discord en issue GitHub.',
    trigger: {
      service: 'discord',
      action: 'new_message',
      config: { channel_id: '#support-bugs' },
    },
    condition: {
      field: 'trigger.content',
      operator: 'contains',
      value: '[BUG]',
    },
    reactions: [
      {
        service: 'github',
        reaction: 'create_issue',
        config: {
          repo: 'Crabe-Corp/Solar',
          title: 'Signalement Discord de {{ trigger.author }}',
        },
      },
    ],
  },
];

export function resolveServiceIcon(service: string): ServiceIconName {
  if (
    service === 'github' ||
    service === 'discord' ||
    service === 'google' ||
    service === 'notion' ||
    service === 'jenkins'
  ) {
    return service;
  }
  return 'orbit';
}

export function formatServiceLabel(service: string): string {
  const found = FALLBACK_SERVICE_CATALOG.find((item) => item.name === service);
  return found?.displayName ?? service;
}

export function formatActionSummary(service: string, actionName: string): string {
  const srv = FALLBACK_SERVICE_CATALOG.find((item) => item.name === service);
  const act = srv?.actions.find((a) => a.name === actionName);
  return act ? `${srv?.displayName ?? service} · ${act.description}` : `${service}.${actionName}`;
}

export function formatReactionSummary(service: string, reactionName: string): string {
  const srv = FALLBACK_SERVICE_CATALOG.find((item) => item.name === service);
  const react = srv?.reactions.find((r) => r.name === reactionName);
  return react
    ? `${srv?.displayName ?? service} · ${react.description}`
    : `${service}.${reactionName}`;
}
