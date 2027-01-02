import { formatMessage, getDictionary, type LocaleCode } from '../i18n';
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

type CatalogServiceKey = 'github' | 'discord' | 'schedule' | 'google' | 'notion' | 'jenkins';

function isCatalogServiceKey(service: string): service is CatalogServiceKey {
  return (
    service === 'github' ||
    service === 'discord' ||
    service === 'schedule' ||
    service === 'google' ||
    service === 'notion' ||
    service === 'jenkins'
  );
}

export function getServiceDescription(service: string, locale?: LocaleCode): string {
  const dict = getDictionary(locale);
  if (isCatalogServiceKey(service)) {
    return dict.services.catalog[service].description;
  }
  return formatMessage(dict.services.fallbackDesc, { name: service });
}

export function getFallbackServiceCatalog(locale?: LocaleCode): ServiceItem[] {
  const c = getDictionary(locale).services.catalog;
  return [
    {
      name: 'github',
      displayName: c.github.displayName,
      actions: [
        {
          name: 'pull_request_opened',
          description: c.github.actions.pull_request_opened,
          outputFields: ['repo', 'number', 'title', 'author', 'branch', 'url'],
        },
        {
          name: 'issue_created',
          description: c.github.actions.issue_created,
          outputFields: ['repo', 'number', 'title', 'author', 'branch', 'url'],
        },
      ],
      reactions: [
        {
          name: 'create_issue',
          description: c.github.reactions.create_issue,
          defaultConfig: { repo: 'Crabe-Corp/AREA', title: '{{ trigger.title }}' },
        },
        {
          name: 'comment_pr_or_issue',
          description: c.github.reactions.comment_pr_or_issue,
          defaultConfig: { repo: 'Crabe-Corp/AREA', body: '{{ trigger.author }}' },
        },
      ],
    },
    {
      name: 'discord',
      displayName: c.discord.displayName,
      actions: [
        {
          name: 'new_message',
          description: c.discord.actions.new_message,
          outputFields: ['message_id', 'content', 'author', 'channel_id', 'created_at'],
        },
      ],
      reactions: [
        {
          name: 'send_message',
          description: c.discord.reactions.send_message,
          defaultConfig: {
            channel_id: '987654321098765432',
            content: '{{ trigger.title }}',
          },
        },
      ],
    },
    {
      name: 'schedule',
      displayName: c.schedule.displayName,
      actions: [
        {
          name: 'cron',
          description: c.schedule.actions.cron,
          outputFields: ['triggered_at', 'cron', 'timezone', 'run_id'],
        },
        {
          name: 'interval',
          description: c.schedule.actions.interval,
          outputFields: ['triggered_at', 'interval_sec', 'run_id'],
        },
      ],
      reactions: [],
    },
    {
      name: 'google',
      displayName: c.google.displayName,
      actions: [
        {
          name: 'new_email',
          description: c.google.actions.new_email,
          outputFields: ['message_id', 'from', 'subject', 'snippet', 'received_at'],
        },
      ],
      reactions: [
        {
          name: 'send_email',
          description: c.google.reactions.send_email,
          defaultConfig: {
            to: 'compta@solar.epitech.eu',
            body: '{{ trigger.subject }}',
          },
        },
        {
          name: 'create_event',
          description: c.google.reactions.create_event,
          defaultConfig: {
            summary: '{{ trigger.subject }}',
            body: '{{ trigger.snippet }}',
          },
        },
      ],
    },
    {
      name: 'notion',
      displayName: c.notion.displayName,
      actions: [
        {
          name: 'new_database_item',
          description: c.notion.actions.new_database_item,
          outputFields: ['page_id', 'title', 'status', 'url', 'created_at'],
        },
      ],
      reactions: [
        {
          name: 'create_database_item',
          description: c.notion.reactions.create_database_item,
          defaultConfig: {
            database_id: 'db_comptabilite_solar',
            title: '{{ trigger.subject }}',
          },
        },
      ],
    },
    {
      name: 'jenkins',
      displayName: c.jenkins.displayName,
      actions: [
        {
          name: 'build_finished',
          description: c.jenkins.actions.build_finished,
          outputFields: ['job', 'build_number', 'status', 'duration', 'url'],
        },
        {
          name: 'deployment_started',
          description: c.jenkins.actions.deployment_started,
          outputFields: ['job', 'build_number', 'status', 'url'],
        },
      ],
      reactions: [
        {
          name: 'trigger_job',
          description: c.jenkins.reactions.trigger_job,
          defaultConfig: { job_name: 'solar-staging-deploy', branch: 'main' },
        },
      ],
    },
    {
      name: 'manual',
      displayName: locale === 'en' ? 'Manual Trigger' : 'Déclencheur manuel',
      actions: [
        {
          name: 'manual_trigger',
          description:
            locale === 'en'
              ? 'Runs the flow on clicking Execute in AREA'
              : 'Lance le workflow au clic sur Exécuter dans AREA',
          outputFields: ['triggered_at', 'triggered_by', 'payload'],
        },
      ],
      reactions: [],
    },
    {
      name: 'webhook',
      displayName: 'Webhook HTTP',
      actions: [
        {
          name: 'incoming_http',
          description:
            locale === 'en'
              ? 'Runs the flow on receiving an HTTP POST request'
              : 'Lance le workflow sur réception d’une requête HTTP POST',
          outputFields: ['method', 'body', 'headers', 'received_at'],
        },
      ],
      reactions: [],
    },
    {
      name: 'subworkflow',
      displayName: locale === 'en' ? 'Sub-Workflow' : 'Sous-workflow',
      actions: [
        {
          name: 'called_by_workflow',
          description:
            locale === 'en'
              ? 'Runs when called by an Execute Workflow node'
              : 'Démarre lorsqu’il est appelé par un autre workflow',
          outputFields: ['caller_workflow_id', 'payload', 'depth', 'triggered_at'],
        },
      ],
      reactions: [
        {
          name: 'execute_workflow',
          description:
            locale === 'en'
              ? 'Execute another workflow in your account'
              : 'Exécuter un autre workflow de ton compte',
          defaultConfig: { workflow_id: '', payload: '{}' },
        },
      ],
    },
    {
      name: 'ai',
      displayName: 'AI (LLM)',
      actions: [],
      reactions: [
        {
          name: 'agent',
          description:
            locale === 'en'
              ? 'AI Agent with pluggable tools (PostgreSQL, GitHub, Discord, Jenkins) and optional Redis memory'
              : 'AI Agent avec outils branchables (PostgreSQL, GitHub, Discord, Jenkins) et mémoire Redis optionnelle',
          defaultConfig: { prompt: '{{ trigger.title }}' },
        },
        {
          name: 'generate',
          description:
            locale === 'en'
              ? 'Generate text or structured JSON fields using an LLM'
              : 'Génère du texte ou du JSON structuré avec un LLM',
          defaultConfig: { prompt: '{{ trigger.title }}' },
        },
        {
          name: 'classify',
          description:
            locale === 'en'
              ? 'Classify input text into one of the provided categories'
              : 'Classe un texte dans une des catégories fournies',
          defaultConfig: { text: '{{ trigger.title }}', categories: 'info, incident' },
        },
      ],
    },
    {
      name: 'database',
      displayName: 'PostgreSQL',
      actions: [],
      reactions: [
        {
          name: 'query_readonly',
          description:
            locale === 'en'
              ? 'Run a read-only SELECT query on your external PostgreSQL database'
              : 'Requête SQL SELECT en lecture seule sur ta base PostgreSQL externe',
          defaultConfig: { query: 'SELECT 1 AS status LIMIT 10' },
        },
      ],
    },
  ];
}

export function localizeServiceCatalog(
  services: ServiceItem[],
  locale?: LocaleCode,
): ServiceItem[] {
  const fallbackByName = new Map(
    getFallbackServiceCatalog(locale).map((item) => [item.name, item]),
  );
  return services.map((srv) => {
    const fb = fallbackByName.get(srv.name);
    if (!fb) return srv;
    return {
      ...srv,
      displayName: fb.displayName,
      actions: srv.actions.map((act) => {
        const fbAct = fb.actions.find((x) => x.name === act.name);
        return fbAct ? { ...act, description: fbAct.description } : act;
      }),
      reactions: srv.reactions.map((react) => {
        const fbReact = fb.reactions.find((x) => x.name === react.name);
        return fbReact ? { ...react, description: fbReact.description } : react;
      }),
    };
  });
}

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
  if (service === 'manual' || service === 'webhook' || service === 'subworkflow') {
    return {};
  }
  return { folder: clean || 'INBOX' };
}

export function buildReactionConfig(
  service: string,
  reaction: string,
  target: string,
  template: string,
): Record<string, unknown> {
  const dict = getDictionary();
  const cleanTarget = target.trim();
  const cleanTpl = template.trim() || dict.api.defaultNotification;

  if (service === 'github') {
    const [repoPart, issuePart] = cleanTarget.split('#', 2);
    const { owner, repo } = splitOwnerRepo(repoPart ?? '');
    if (reaction === 'comment_pr_or_issue') {
      const parsedNum = issuePart ? Number.parseInt(issuePart.trim(), 10) : Number.NaN;
      const numberValue: number | string = Number.isFinite(parsedNum)
        ? parsedNum
        : issuePart?.trim() || 42;
      return { owner, repo, number: numberValue, body: cleanTpl };
    }
    return { owner, repo, title: cleanTpl };
  }
  if (service === 'discord') {
    if (cleanTarget.startsWith('https://')) {
      return { webhook_url: cleanTarget, content: cleanTpl };
    }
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
      subject: dict.api.defaultNotification,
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
  if (service === 'database') {
    return { query: cleanTpl || 'SELECT 1 AS status LIMIT 10' };
  }
  if (service === 'subworkflow') {
    let parsedPayload: unknown = cleanTpl;
    if (cleanTpl.startsWith('{') || cleanTpl.startsWith('[')) {
      try {
        parsedPayload = JSON.parse(cleanTpl);
      } catch {
        parsedPayload = cleanTpl;
      }
    }
    return { workflow_id: cleanTarget, payload: parsedPayload };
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
      ? cfg.number !== undefined && cfg.number !== null
        ? `${cfg.owner}/${cfg.repo}#${String(cfg.number)}`
        : `${cfg.owner}/${cfg.repo}`
      : String(
          cfg.channel_id ??
            cfg.webhook_url ??
            cfg.to ??
            cfg.database_id ??
            cfg.job_name ??
            cfg.workflow_id ??
            cfg.target ??
            '',
        );
  const template =
    typeof cfg.payload === 'object' && cfg.payload !== null
      ? JSON.stringify(cfg.payload)
      : String(
          cfg.content ?? cfg.body ?? cfg.title ?? cfg.summary ?? cfg.payload ?? '{{ trigger.title }}',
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

export function getInitialServices(locale?: LocaleCode): ServiceConnectionStatus[] {
  const dict = getDictionary(locale);
  const c = dict.services.catalog;
  return [
    {
      service: 'github',
      display_name: c.github.displayName,
      auth_type: 'oauth2',
      connected: true,
      scopes: ['repo', 'issues:write'],
      expires_at: '2027-01-06T12:00:00Z',
      description: c.github.description,
      account_hint: '@alex-epitech',
    },
    {
      service: 'discord',
      display_name: c.discord.displayName,
      auth_type: 'api_key',
      connected: true,
      scopes: ['messages.read', 'chat:write'],
      expires_at: null,
      description: c.discord.description,
      account_hint: 'Solar · #ops',
    },
    {
      service: 'google',
      display_name: c.google.displayName,
      auth_type: 'oauth2',
      connected: true,
      scopes: ['gmail.readonly', 'gmail.send', 'calendar.events'],
      expires_at: '2027-01-06T18:00:00Z',
      description: c.google.description,
      account_hint: 'test@test.fr',
    },
    {
      service: 'notion',
      display_name: c.notion.displayName,
      auth_type: 'oauth2',
      connected: true,
      scopes: ['databases:read', 'pages:write'],
      expires_at: '2027-01-06T08:00:00Z',
      description: c.notion.description,
      account_hint: 'Crabe-Corp',
    },
    {
      service: 'jenkins',
      display_name: c.jenkins.displayName,
      auth_type: 'api_key',
      connected: false,
      scopes: ['job:build', 'job:read'],
      expires_at: null,
      description: c.jenkins.description,
      account_hint: dict.api.disconnectedHint,
    },
  ];
}

export function getInitialWorkflows(locale?: LocaleCode): WorkflowResponse[] {
  const s = getDictionary(locale).seed.workflows;
  return [
    {
      id: '10000000-0000-4000-8000-000000000101',
      user_id: DEFAULT_USER.id,
      name: s.wf101.name,
      description: s.wf101.description,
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
            content: 'PR #{{ trigger.number }} · {{ trigger.author }} : {{ trigger.title }}',
          },
        },
      ],
      created_at: '2026-12-07T10:15:00Z',
      updated_at: '2026-12-07T11:30:00Z',
    },
    {
      id: '10000000-0000-4000-8000-000000000102',
      user_id: DEFAULT_USER.id,
      name: s.wf102.name,
      description: s.wf102.description,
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
      name: s.wf103.name,
      description: s.wf103.description,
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
            content: 'Solar · {{ trigger.triggered_at }}',
          },
        },
      ],
      created_at: '2026-12-07T08:00:00Z',
      updated_at: '2026-12-07T08:00:00Z',
    },
  ];
}

export function getInitialLogs(locale?: LocaleCode): ExecutionLogResponse[] {
  const dict = getDictionary(locale);
  return [
    {
      id: 1,
      area_id: '10000000-0000-4000-8000-000000000101',
      area_name: dict.seed.workflows.wf101.name,
      summary: dict.seed.logs.prShared,
      status: 'success',
      steps_count: 1,
      trigger_payload: { number: 18, title: 'MVP-04 workflow engine' },
      step_results: [],
      error_message: null,
      duration_ms: 114,
      executed_at: formatMessage(dict.api.minutesAgo, { min: 12 }),
    },
    {
      id: 2,
      area_id: '10000000-0000-4000-8000-000000000102',
      area_name: dict.seed.workflows.wf102.name,
      summary: dict.seed.logs.invoiceArchived,
      status: 'success',
      steps_count: 1,
      trigger_payload: { subject: 'Facture #OVH-8841' },
      step_results: [],
      error_message: null,
      duration_ms: 168,
      executed_at: formatMessage(dict.api.minutesAgo, { min: 45 }),
    },
  ];
}

export function getWorkflowTemplates(locale?: LocaleCode): WorkflowTemplate[] {
  const t = getDictionary(locale).explorer.templates;
  return [
    {
      id: 'tpl-cron-discord',
      category: 'communication',
      name: t['tpl-cron-discord'].name,
      description: t['tpl-cron-discord'].description,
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
            content: 'Solar · {{ trigger.triggered_at }}',
          },
        },
      ],
    },
    {
      id: 'tpl-pr-deploy',
      category: 'tech',
      name: t['tpl-pr-deploy'].name,
      description: t['tpl-pr-deploy'].description,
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
      category: 'productivity',
      name: t['tpl-mail-calendar'].name,
      description: t['tpl-mail-calendar'].description,
      trigger: {
        service: 'google',
        action: 'new_email',
        config: { folder: 'INBOX' },
      },
      condition: {
        field: 'trigger.subject',
        operator: 'contains',
        value: 'Meeting',
      },
      reactions: [
        {
          service: 'google',
          reaction: 'create_event',
          config: {
            summary: '{{ trigger.subject }}',
            start_time: '2026-12-08T10:00:00Z',
            end_time: '2026-12-08T10:30:00Z',
          },
        },
      ],
    },
    {
      id: 'tpl-discord-issue',
      category: 'tech',
      name: t['tpl-discord-issue'].name,
      description: t['tpl-discord-issue'].description,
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
            title: 'Bug · {{ trigger.author }}',
          },
        },
      ],
    },
  ];
}

export function resolveServiceIcon(service: string): ServiceIconName {
  if (isCatalogServiceKey(service)) {
    return service;
  }
  return 'orbit';
}

export function formatServiceLabel(service: string, locale?: LocaleCode): string {
  const dict = getDictionary(locale);
  if (isCatalogServiceKey(service)) {
    return dict.services.catalog[service].displayName;
  }
  if (service === 'manual') return locale === 'en' ? 'Manual Trigger' : 'Déclencheur manuel';
  if (service === 'webhook') return 'Webhook HTTP';
  if (service === 'subworkflow') return locale === 'en' ? 'Sub-Workflow' : 'Sous-workflow';
  return service;
}
