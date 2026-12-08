import type {
  ConditionSpec,
  ExecutionLogResponse,
  ReactionSpec,
  ServiceConnectionStatus,
  ServiceIconName,
  ServiceItem,
  TriggerSpec,
  UserProfileResponse,
  WorkflowResponse,
  WorkflowTemplate,
} from '../types/api';

export const DEFAULT_USER: UserProfileResponse = {
  id: '00000000-0000-0000-0000-000000000001',
  name: 'Alex',
  email: 'test@test.fr',
  role: 'user',
  locale: 'fr',
  is_verified: true,
  created_at: '2026-12-01T09:00:00Z',
};

export const SERVICE_DESCRIPTIONS: Record<string, string> = {
  github: 'Webhooks Pull Requests, issues et commentaires automatisés.',
  discord: "Notifications d'équipe temps réel et écoute de salons dédiés.",
  google: "Détection de factures Gmail, envoi d'e-mails et agenda Calendar.",
  notion: 'Archivage structuré de factures, tickets et notes projet.',
  jenkins: 'Surveillance des builds CI/CD et déclenchement de jobs à distance.',
  schedule: 'Déclencheur interne récurrent (Cron 5 champs ou intervalle).',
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
        defaultConfig: { repo: 'Crabe-Corp/AREA', title: 'Suivi : {{ trigger.title }}' },
      },
      {
        name: 'comment_pr_or_issue',
        description: 'Ajouter un commentaire sur la PR ou issue',
        defaultConfig: {
          repo: 'Crabe-Corp/AREA',
          body: 'Pris en charge automatiquement pour {{ trigger.author }}',
        },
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
          channel_id: '987654321098765432',
          content: 'Nouvelle activité : {{ trigger.title }}',
        },
      },
    ],
  },
  {
    name: 'schedule',
    displayName: 'Planificateur Cron',
    actions: [
      {
        name: 'cron',
        description: 'Déclenchement périodique Cron (sans jeton requis)',
        outputFields: ['triggered_at', 'cron', 'timezone', 'run_id'],
      },
      {
        name: 'interval',
        description: 'Déclenchement toutes les N secondes',
        outputFields: ['triggered_at', 'interval_sec', 'run_id'],
      },
    ],
    reactions: [],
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
        description: 'Envoyer un e-mail via Gmail',
        defaultConfig: {
          to: 'compta@solar.epitech.eu',
          body: 'Archive : {{ trigger.subject }}',
        },
      },
      {
        name: 'create_event',
        description: 'Créer un événement Google Calendar',
        defaultConfig: {
          summary: 'Revue Solar',
          body: 'Suivi automatique',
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
          database_id: 'db_comptabilite_solar',
          title: '{{ trigger.subject }}',
        },
      },
    ],
  },
  {
    name: 'jenkins',
    displayName: 'Jenkins',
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
        defaultConfig: { job_name: 'solar-staging-deploy', branch: 'main' },
      },
    ],
  },
];

function splitOwnerRepo(raw: string): { owner: string; repo: string } {
  const clean = raw.trim() || 'Crabe-Corp/AREA';
  const idx = clean.indexOf('/');
  if (idx <= 0 || idx === clean.length - 1) {
    return { owner: 'Crabe-Corp', repo: clean.replace(/\//g, '') || 'AREA' };
  }
  return {
    owner: clean.slice(0, idx).trim(),
    repo: clean.slice(idx + 1).trim(),
  };
}

/* Construit les dictionnaires config attendus par validate_workflow_detailed (strict_params=True) */
export function buildTriggerConfig(
  service: string,
  action: string,
  target: string,
): Record<string, unknown> {
  const clean = target.trim();
  if (service === 'github') {
    return splitOwnerRepo(clean);
  }
  if (service === 'discord') {
    return { channel_id: clean || '987654321098765432' };
  }
  if (service === 'schedule') {
    if (action === 'interval') {
      const parsed = Number.parseInt(clean, 10);
      return { interval_sec: Number.isFinite(parsed) && parsed > 0 ? parsed : 300 };
    }
    return { cron: clean && clean.split(/\s+/).length === 5 ? clean : '0 9 * * 1-5' };
  }
  if (service === 'notion') {
    return { database_id: clean || 'db_comptabilite_solar' };
  }
  if (service === 'jenkins') {
    return { job_name: clean || 'solar-main-ci' };
  }
  return { folder: clean || 'INBOX' };
}

export function buildReactionConfig(
  service: string,
  reaction: string,
  target: string,
  template: string,
): Record<string, unknown> {
  const cleanTarget = target.trim();
  const cleanTpl = template.trim() || 'Notification Solar';

  if (service === 'github') {
    const { owner, repo } = splitOwnerRepo(cleanTarget);
    if (reaction === 'comment_pr_or_issue') {
      return { owner, repo, number: 42, body: cleanTpl };
    }
    return { owner, repo, title: cleanTpl };
  }
  if (service === 'discord') {
    return { channel_id: cleanTarget || '987654321098765432', content: cleanTpl };
  }
  if (service === 'google') {
    if (reaction === 'create_event') {
      return {
        summary: cleanTpl,
        start_time: '2026-12-08T09:00:00Z',
        end_time: '2026-12-08T09:30:00Z',
      };
    }
    return {
      to: cleanTarget.includes('@') ? cleanTarget : 'compta@solar.epitech.eu',
      subject: 'Notification Solar',
      body: cleanTpl,
    };
  }
  if (service === 'notion') {
    return {
      database_id: cleanTarget || 'db_comptabilite_solar',
      title: cleanTpl,
    };
  }
  if (service === 'jenkins') {
    return { job_name: cleanTarget || 'solar-staging-deploy' };
  }
  return { target: cleanTarget, content: cleanTpl };
}

export function extractTriggerTarget(trigger: TriggerSpec): string {
  const cfg = trigger.config ?? {};
  if (typeof cfg.owner === 'string' && typeof cfg.repo === 'string') {
    return `${cfg.owner}/${cfg.repo}`;
  }
  const scalar =
    cfg.channel_id ??
    cfg.cron ??
    cfg.interval_sec ??
    cfg.database_id ??
    cfg.job_name ??
    cfg.folder ??
    cfg.source;
  return scalar !== undefined && scalar !== null ? String(scalar) : '';
}

export function extractReactionFields(reaction: ReactionSpec): {
  target: string;
  template: string;
} {
  const cfg = reaction.config ?? {};
  const target =
    typeof cfg.owner === 'string' && typeof cfg.repo === 'string'
      ? `${cfg.owner}/${cfg.repo}`
      : String(
          cfg.channel_id ??
            cfg.to ??
            cfg.database_id ??
            cfg.job_name ??
            cfg.target ??
            '',
        );
  const template = String(
    cfg.content ?? cfg.body ?? cfg.title ?? cfg.summary ?? '{{ trigger.title }}',
  );
  return { target, template };
}

export function collectWorkflowReactions(workflow: {
  reactions: ReactionSpec[];
  condition?: ConditionSpec | null;
}): ReactionSpec[] {
  return [
    ...workflow.reactions,
    ...(workflow.condition?.then_reactions ?? []),
    ...(workflow.condition?.else_reactions ?? []),
  ];
}

export const INITIAL_SERVICES: ServiceConnectionStatus[] = [
  {
    service: 'github',
    display_name: 'GitHub',
    auth_type: 'oauth2',
    connected: true,
    scopes: ['repo', 'issues:write'],
    expires_at: '2027-01-06T12:00:00Z',
    description: SERVICE_DESCRIPTIONS.github,
    account_hint: '@alex-epitech',
  },
  {
    service: 'discord',
    display_name: 'Discord',
    auth_type: 'api_key',
    connected: true,
    scopes: ['messages.read', 'chat:write'],
    expires_at: null,
    description: SERVICE_DESCRIPTIONS.discord,
    account_hint: 'Serveur Solar · #ops',
  },
  {
    service: 'google',
    display_name: 'Google Workspace',
    auth_type: 'oauth2',
    connected: true,
    scopes: ['gmail.readonly', 'gmail.send', 'calendar.events'],
    expires_at: '2027-01-06T18:00:00Z',
    description: SERVICE_DESCRIPTIONS.google,
    account_hint: 'test@test.fr',
  },
  {
    service: 'notion',
    display_name: 'Notion',
    auth_type: 'oauth2',
    connected: true,
    scopes: ['databases:read', 'pages:write'],
    expires_at: '2027-01-06T08:00:00Z',
    description: SERVICE_DESCRIPTIONS.notion,
    account_hint: 'Workspace Crabe-Corp',
  },
  {
    service: 'jenkins',
    display_name: 'Jenkins',
    auth_type: 'api_key',
    connected: false,
    scopes: ['job:build', 'job:read'],
    expires_at: null,
    description: SERVICE_DESCRIPTIONS.jenkins,
    account_hint: 'Non connecté',
  },
];

export const INITIAL_WORKFLOWS: WorkflowResponse[] = [
  {
    id: '10000000-0000-4000-8000-000000000101',
    user_id: DEFAULT_USER.id,
    name: 'Veille Pull Requests GitHub → Discord',
    description: "Notifie le salon #releases dès qu'une PR cible la branche main.",
    enabled: true,
    pinnedHome: true,
    trigger: {
      service: 'github',
      action: 'pull_request_opened',
      config: { owner: 'Crabe-Corp', repo: 'AREA' },
    },
    condition: {
      field: 'trigger.branch',
      operator: 'eq',
      value: 'main',
    },
    reactions: [
      {
        service: 'discord',
        reaction: 'send_message',
        config: {
          channel_id: '987654321098765432',
          content: 'PR #{{ trigger.number }} par {{ trigger.author }} : {{ trigger.title }}',
        },
      },
    ],
    created_at: '2026-12-07T10:15:00Z',
    updated_at: '2026-12-07T11:30:00Z',
  },
  {
    id: '10000000-0000-4000-8000-000000000102',
    user_id: DEFAULT_USER.id,
    name: 'Factures Gmail archivées dans Notion',
    description: 'Ajoute chaque facture reçue par e-mail dans Notion.',
    enabled: true,
    pinnedHome: true,
    trigger: {
      service: 'google',
      action: 'new_email',
      config: { folder: 'INBOX' },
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
        config: {
          database_id: 'db_comptabilite_solar',
          title: '{{ trigger.subject }} ({{ trigger.from }})',
        },
      },
    ],
    created_at: '2026-12-07T09:00:00Z',
    updated_at: '2026-12-07T11:10:00Z',
  },
  {
    id: '10000000-0000-4000-8000-000000000103',
    user_id: DEFAULT_USER.id,
    name: 'Rappel stand-up quotidien Cron → Discord',
    description: 'Envoie un rappel de stand-up du lundi au vendredi à 09h00.',
    enabled: true,
    pinnedHome: false,
    trigger: {
      service: 'schedule',
      action: 'cron',
      config: { cron: '0 9 * * 1-5' },
    },
    condition: null,
    reactions: [
      {
        service: 'discord',
        reaction: 'send_message',
        config: {
          channel_id: '987654321098765432',
          content: 'Stand-up Solar démarré à {{ trigger.triggered_at }}',
        },
      },
    ],
    created_at: '2026-12-07T08:00:00Z',
    updated_at: '2026-12-07T08:00:00Z',
  },
];

export const INITIAL_LOGS: ExecutionLogResponse[] = [
  {
    id: 1,
    area_id: '10000000-0000-4000-8000-000000000101',
    area_name: 'Veille Pull Requests GitHub → Discord',
    summary: 'PR #18 partagée dans Discord',
    status: 'success',
    steps_count: 1,
    trigger_payload: { number: 18, title: 'MVP-04 workflow engine' },
    step_results: [],
    error_message: null,
    duration_ms: 114,
    executed_at: 'Il y a 12 min',
  },
  {
    id: 2,
    area_id: '10000000-0000-4000-8000-000000000102',
    area_name: 'Factures Gmail archivées dans Notion',
    summary: 'Facture Décembre #OVH-8841 archivée',
    status: 'success',
    steps_count: 1,
    trigger_payload: { subject: 'Facture Décembre #OVH-8841' },
    step_results: [],
    error_message: null,
    duration_ms: 168,
    executed_at: 'Il y a 45 min',
  },
];

export const WORKFLOW_TEMPLATES: WorkflowTemplate[] = [
  {
    id: 'tpl-cron-discord',
    category: 'Communication',
    name: 'Rappel d’équipe quotidien (Cron)',
    description: 'Publie un message automatique sur Discord chaque matin ouvré.',
    trigger: {
      service: 'schedule',
      action: 'cron',
      config: { cron: '0 9 * * 1-5' },
    },
    condition: null,
    reactions: [
      {
        service: 'discord',
        reaction: 'send_message',
        config: {
          channel_id: '987654321098765432',
          content: 'Point quotidien lancé à {{ trigger.triggered_at }}',
        },
      },
    ],
  },
  {
    id: 'tpl-pr-deploy',
    category: 'Tech & DevOps',
    name: 'Pré-déploiement Jenkins sur PR GitHub',
    description: 'Lance un job Jenkins dès qu’une Pull Request est ouverte.',
    trigger: {
      service: 'github',
      action: 'pull_request_opened',
      config: { owner: 'Crabe-Corp', repo: 'AREA' },
    },
    condition: null,
    reactions: [
      {
        service: 'jenkins',
        reaction: 'trigger_job',
        config: { job_name: 'solar-preview-env' },
      },
    ],
  },
  {
    id: 'tpl-mail-calendar',
    category: 'Productivité',
    name: 'Rendez-vous Calendar depuis Gmail',
    description: 'Planifie un créneau lorsqu’un mail mentionne « Réunion ».',
    trigger: {
      service: 'google',
      action: 'new_email',
      config: { folder: 'INBOX' },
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
        config: {
          summary: 'Suivi : {{ trigger.subject }}',
          start_time: '2026-12-08T10:00:00Z',
          end_time: '2026-12-08T10:30:00Z',
        },
      },
    ],
  },
  {
    id: 'tpl-discord-issue',
    category: 'Tech & DevOps',
    name: 'Signalement Discord vers Issue GitHub',
    description: 'Transforme un message tagué [BUG] sur Discord en issue GitHub.',
    trigger: {
      service: 'discord',
      action: 'new_message',
      config: { channel_id: '987654321098765432' },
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
          owner: 'Crabe-Corp',
          repo: 'AREA',
          title: 'Bug signalé par {{ trigger.author }}',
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
    service === 'jenkins' ||
    service === 'schedule'
  ) {
    return service;
  }
  return 'orbit';
}

export function formatServiceLabel(service: string): string {
  const found = FALLBACK_SERVICE_CATALOG.find((item) => item.name === service);
  return found?.displayName ?? service;
}
