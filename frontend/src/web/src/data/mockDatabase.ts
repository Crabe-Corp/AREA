import { formatMessage, getDictionary } from '../i18n';
import enDict from '../i18n/locales/en.json';
import frDict from '../i18n/locales/fr.json';
import {
  DEFAULT_USER,
  collectWorkflowReactions,
  formatServiceLabel,
  getServiceDescription,
} from './seedData';
import type {
  ConditionSpec,
  ExecutionLogResponse,
  ExecutionStatus,
  HookPollNowResponse,
  HookResponse,
  HookTriggerType,
  HookUpdateRequest,
  LoginRequest,
  PreflightReport,
  ReactionSpec,
  RegisterRequest,
  ServiceConnectionStatus,
  StepResultItem,
  TriggerSpec,
  UserProfileResponse,
  WebhookSecretRotateResponse,
  WorkflowCreateRequest,
  WorkflowResponse,
  WorkflowRunResponse,
  WorkflowUpdateRequest,
} from '../types/api';

const MOCK_DB_STORAGE_KEY = 'solar_mock_postgres_v1';

interface DbUserRow {
  id: string;
  name: string;
  email: string;
  password_plain: string | null;
  role: 'user' | 'admin';
  locale: 'fr' | 'en';
  is_verified: boolean;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

interface DbOidcAccountRow {
  id: string;
  user_id: string;
  provider: 'google' | 'github';
  provider_user_id: string;
  email: string;
  created_at: string;
}

interface DbServiceRow {
  id: string;
  name: string;
  display_name: string;
  auth_type: 'oauth2' | 'api_key';
  is_enabled: boolean;
  metadata: { description?: string; default_scopes?: string[] };
  created_at: string;
}

interface DbOAuthTokenRow {
  id: string;
  user_id: string;
  service_id: string;
  encrypted_access_token: string;
  encrypted_refresh_token: string | null;
  nonce_iv: string;
  scopes: string | null;
  expires_at: string | null;
  revoked_at: string | null;
  created_at: string;
  updated_at: string;
}

interface DbAreaRow {
  id: string;
  user_id: string;
  name: string;
  description: string | null;
  enabled: boolean;
  trigger: TriggerSpec;
  condition: ConditionSpec | null;
  reactions: ReactionSpec[];
  created_at: string;
  updated_at: string;
}

interface DbHookRow {
  id: string;
  area_id: string;
  service_id: string;
  trigger_type: 'poll' | 'webhook';
  poll_interval_sec: number;
  enabled: boolean;
  has_webhook_secret?: boolean;
  last_cursor?: string | null;
  last_polled_at: string | null;
  created_at: string;
}

type DbLogStatus = 'pending' | 'run' | 'ok' | 'err';

interface DbExecutionLogRow {
  id: number;
  area_id: string;
  hook_id: string | null;
  status: DbLogStatus;
  steps_count: number;
  trigger_payload: Record<string, unknown>;
  step_results: Record<string, unknown>[];
  error_message: string | null;
  duration_ms: number | null;
  executed_at: string;
}

interface MockPostgresSchema {
  users: DbUserRow[];
  oidc_accounts: DbOidcAccountRow[];
  services: DbServiceRow[];
  oauth_tokens: DbOAuthTokenRow[];
  areas: DbAreaRow[];
  hooks: DbHookRow[];
  execution_logs: DbExecutionLogRow[];
  next_log_id: number;
}

function buildInitialSchema(): MockPostgresSchema {
  const now = new Date();
  const iso = (offsetMin = 0) => new Date(now.getTime() + offsetMin * 60_000).toISOString();
  const in30Days = iso(60 * 24 * 30);

  const dict = getDictionary();
  const services: DbServiceRow[] = [
    {
      id: '20000000-0000-4000-8000-000000000001',
      name: 'github',
      display_name: dict.services.catalog.github.displayName,
      auth_type: 'oauth2',
      is_enabled: true,
      metadata: {
        description: getServiceDescription('github'),
        default_scopes: ['repo', 'issues:write'],
      },
      created_at: iso(-2880),
    },
    {
      id: '20000000-0000-4000-8000-000000000002',
      name: 'discord',
      display_name: dict.services.catalog.discord.displayName,
      auth_type: 'api_key',
      is_enabled: true,
      metadata: {
        description: getServiceDescription('discord'),
        default_scopes: ['messages.read', 'chat:write'],
      },
      created_at: iso(-2880),
    },
    {
      id: '20000000-0000-4000-8000-000000000003',
      name: 'google',
      display_name: dict.services.catalog.google.displayName,
      auth_type: 'oauth2',
      is_enabled: true,
      metadata: {
        description: getServiceDescription('google'),
        default_scopes: ['gmail.readonly', 'gmail.send', 'calendar.events'],
      },
      created_at: iso(-2880),
    },
    {
      id: '20000000-0000-4000-8000-000000000004',
      name: 'notion',
      display_name: dict.services.catalog.notion.displayName,
      auth_type: 'oauth2',
      is_enabled: true,
      metadata: {
        description: getServiceDescription('notion'),
        default_scopes: ['databases:read', 'pages:write'],
      },
      created_at: iso(-2880),
    },
    {
      id: '20000000-0000-4000-8000-000000000005',
      name: 'jenkins',
      display_name: dict.services.catalog.jenkins.displayName,
      auth_type: 'api_key',
      is_enabled: true,
      metadata: {
        description: getServiceDescription('jenkins'),
        default_scopes: ['job:build', 'job:read'],
      },
      created_at: iso(-2880),
    },
  ];

  const users: DbUserRow[] = [
    {
      id: DEFAULT_USER.id,
      name: 'Alex',
      email: 'test@test.fr',
      password_plain: 'test123',
      role: 'user',
      locale: 'fr',
      is_verified: true,
      is_active: true,
      created_at: iso(-4320),
      updated_at: iso(-60),
    },
    {
      id: '00000000-0000-0000-0000-000000000002',
      name: 'Camille',
      email: 'camille@solar.epitech.eu',
      password_plain: 'SolarAdmin2026!',
      role: 'admin',
      locale: 'fr',
      is_verified: true,
      is_active: true,
      created_at: iso(-4320),
      updated_at: iso(-120),
    },
  ];

  const oauth_tokens: DbOAuthTokenRow[] = services
    .filter((s) => s.name !== 'jenkins')
    .map((s, idx) => ({
      id: `30000000-0000-4000-8000-00000000000${idx + 1}`,
      user_id: DEFAULT_USER.id,
      service_id: s.id,
      encrypted_access_token: `aes256gcm_${s.name}_ciphertext`,
      encrypted_refresh_token: s.auth_type === 'oauth2' ? `aes256gcm_${s.name}_refresh` : null,
      nonce_iv: 'iv_96b_mock',
      scopes: (s.metadata.default_scopes ?? []).join(','),
      expires_at: s.auth_type === 'oauth2' ? in30Days : null,
      revoked_at: null,
      created_at: iso(-1440),
      updated_at: iso(-1440),
    }));

  const areas: DbAreaRow[] = [
    {
      id: '10000000-0000-4000-8000-000000000101',
      user_id: DEFAULT_USER.id,
      name: dict.seed.workflows.wf101.name,
      description: dict.seed.workflows.wf101.description,
      enabled: true,
      trigger: {
        service: 'github',
        action: 'pull_request_opened',
        config: { owner: 'Crabe-Corp', repo: 'AREA' },
      },
      condition: {
        field: 'trigger.branch',
        operator: 'eq',
        value: 'main',
        then_reactions: [],
        else_reactions: [],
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
      created_at: iso(-360),
      updated_at: iso(-15),
    },
    {
      id: '10000000-0000-4000-8000-000000000102',
      user_id: DEFAULT_USER.id,
      name: dict.seed.workflows.wf102.name,
      description: dict.seed.workflows.wf102.description,
      enabled: true,
      trigger: {
        service: 'google',
        action: 'new_email',
        config: { folder: 'INBOX' },
      },
      condition: {
        field: 'trigger.subject',
        operator: 'contains',
        value: 'Facture',
        then_reactions: [],
        else_reactions: [],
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
      created_at: iso(-300),
      updated_at: iso(-45),
    },
    {
      id: '10000000-0000-4000-8000-000000000103',
      user_id: DEFAULT_USER.id,
      name: dict.seed.workflows.wf103.name,
      description: dict.seed.workflows.wf103.description,
      enabled: true,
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
      created_at: iso(-240),
      updated_at: iso(-180),
    },
    {
      id: '10000000-0000-4000-8000-000000000104',
      user_id: DEFAULT_USER.id,
      name: dict.seed.workflows.wf104.name,
      description: dict.seed.workflows.wf104.description,
      enabled: false,
      trigger: {
        service: 'jenkins',
        action: 'build_finished',
        config: { job_name: 'solar-main-ci' },
      },
      condition: {
        field: 'trigger.status',
        operator: 'eq',
        value: 'FAILURE',
        then_reactions: [],
        else_reactions: [],
      },
      reactions: [
        {
          service: 'github',
          reaction: 'create_issue',
          config: {
            owner: 'Crabe-Corp',
            repo: 'AREA',
            title: 'CI · {{ trigger.job }} (#{{ trigger.build_number }})',
          },
        },
      ],
      created_at: iso(-180),
      updated_at: iso(-120),
    },
  ];

  const hooks: DbHookRow[] = [
    {
      id: '40000000-0000-4000-8000-000000000001',
      area_id: areas[0].id,
      service_id: services[0].id,
      trigger_type: 'webhook',
      poll_interval_sec: 60,
      enabled: true,
      has_webhook_secret: true,
      last_polled_at: iso(-12),
      created_at: areas[0].created_at,
    },
    {
      id: '40000000-0000-4000-8000-000000000002',
      area_id: areas[1].id,
      service_id: services[2].id,
      trigger_type: 'poll',
      poll_interval_sec: 60,
      enabled: true,
      has_webhook_secret: false,
      last_polled_at: iso(-45),
      created_at: areas[1].created_at,
    },
    {
      id: '40000000-0000-4000-8000-000000000004',
      area_id: areas[2].id,
      service_id: 'schedule-internal',
      trigger_type: 'poll',
      poll_interval_sec: 60,
      enabled: true,
      has_webhook_secret: false,
      last_polled_at: iso(-180),
      created_at: areas[2].created_at,
    },
    {
      id: '40000000-0000-4000-8000-000000000003',
      area_id: areas[3].id,
      service_id: services[4].id,
      trigger_type: 'poll',
      poll_interval_sec: 120,
      enabled: false,
      has_webhook_secret: false,
      last_polled_at: null,
      created_at: areas[3].created_at,
    },
  ];

  const execution_logs: DbExecutionLogRow[] = [
    {
      id: 101,
      area_id: areas[0].id,
      hook_id: hooks[0].id,
      status: 'ok',
      steps_count: 1,
      trigger_payload: {
        repo: 'Crabe-Corp/AREA',
        number: 18,
        title: 'MVP-04 workflow engine & preflight',
        author: 'lucas',
        branch: 'main',
      },
      step_results: [
        { step_id: 'step_1', node_type: 'reaction', service: 'discord', status: 'success' },
      ],
      error_message: null,
      duration_ms: 114,
      executed_at: iso(-12),
    },
    {
      id: 102,
      area_id: areas[1].id,
      hook_id: hooks[1].id,
      status: 'ok',
      steps_count: 1,
      trigger_payload: {
        from: 'facturation@ovhcloud.com',
        subject: 'Facture Décembre #OVH-8841',
      },
      step_results: [
        { step_id: 'step_1', node_type: 'reaction', service: 'notion', status: 'success' },
      ],
      error_message: null,
      duration_ms: 168,
      executed_at: iso(-45),
    },
    {
      id: 103,
      area_id: areas[2].id,
      hook_id: null,
      status: 'ok',
      steps_count: 1,
      trigger_payload: { cron: '0 9 * * 1-5', triggered_at: iso(-180) },
      step_results: [
        { step_id: 'step_1', node_type: 'reaction', service: 'discord', status: 'success' },
      ],
      error_message: null,
      duration_ms: 62,
      executed_at: iso(-180),
    },
    {
      id: 104,
      area_id: areas[3].id,
      hook_id: hooks[2].id,
      status: 'err',
      steps_count: 0,
      trigger_payload: { job: 'solar-main-ci', build_number: 84, status: 'FAILURE' },
      step_results: [],
      error_message: formatMessage(dict.api.missingToken, { service: 'jenkins' }),
      duration_ms: 38,
      executed_at: iso(-960),
    },
  ];

  return {
    users,
    oidc_accounts: [],
    services,
    oauth_tokens,
    areas,
    hooks,
    execution_logs,
    next_log_id: 105,
  };
}

function loadDb(): MockPostgresSchema {
  try {
    const raw = window.localStorage.getItem(MOCK_DB_STORAGE_KEY);
    if (raw) {
      const parsed = JSON.parse(raw) as MockPostgresSchema;
      if (Array.isArray(parsed.users) && Array.isArray(parsed.areas)) {
        return parsed;
      }
    }
  } catch {
    // Recrée un jeu propre si localStorage est invalide
  }
  const fresh = buildInitialSchema();
  saveDb(fresh);
  return fresh;
}

function saveDb(db: MockPostgresSchema): void {
  window.localStorage.setItem(MOCK_DB_STORAGE_KEY, JSON.stringify(db));
}

export function resetMockDatabase(): Record<string, number> {
  const fresh = buildInitialSchema();
  saveDb(fresh);
  return {
    users: fresh.users.length,
    services: fresh.services.length,
    oauth_tokens: fresh.oauth_tokens.length,
    areas: fresh.areas.length,
    execution_logs: fresh.execution_logs.length,
  };
}

function rowToUserProfile(u: DbUserRow): UserProfileResponse {
  return {
    id: u.id,
    name: u.name,
    email: u.email,
    role: u.role,
    locale: u.locale,
    is_verified: u.is_verified,
    created_at: u.created_at,
  };
}

const SEED_AREA_KEYS: Record<
  string,
  keyof typeof frDict.seed.workflows
> = {
  '10000000-0000-4000-8000-000000000101': 'wf101',
  '10000000-0000-4000-8000-000000000102': 'wf102',
  '10000000-0000-4000-8000-000000000103': 'wf103',
  '10000000-0000-4000-8000-000000000104': 'wf104',
};

function rowToWorkflow(a: DbAreaRow): WorkflowResponse {
  const seedKey = SEED_AREA_KEYS[a.id];
  const dict = getDictionary();
  let localizedName = a.name;
  let localizedDesc = a.description ?? '';

  if (seedKey) {
    const isDefaultName =
      a.name === frDict.seed.workflows[seedKey].name ||
      a.name === enDict.seed.workflows[seedKey].name;
    if (isDefaultName) {
      localizedName = dict.seed.workflows[seedKey].name;
      localizedDesc = dict.seed.workflows[seedKey].description;
    }
  }

  return {
    id: a.id,
    user_id: a.user_id,
    name: localizedName,
    description: localizedDesc,
    enabled: a.enabled,
    pinnedHome: a.enabled,
    trigger: a.trigger,
    condition: a.condition,
    reactions: a.reactions,
    created_at: a.created_at,
    updated_at: a.updated_at,
  };
}

function mapDbLogStatus(status: DbLogStatus): ExecutionStatus {
  if (status === 'ok') return 'success';
  if (status === 'err') return 'failed';
  if (status === 'run') return 'running';
  return 'pending';
}

export function mockDbLogin(payload: LoginRequest): UserProfileResponse {
  const dict = getDictionary();
  const db = loadDb();
  const cleanEmail = payload.email.trim().toLowerCase();
  const user = db.users.find((u) => u.email.toLowerCase() === cleanEmail);
  if (!user || !user.is_active) {
    throw new Error(dict.api.accountNotFound);
  }
  if (user.password_plain && user.password_plain !== payload.password) {
    throw new Error(dict.api.wrongPassword);
  }
  return rowToUserProfile(user);
}

export function mockDbRegister(payload: RegisterRequest): UserProfileResponse {
  const dict = getDictionary();
  const db = loadDb();
  const cleanEmail = payload.email.trim().toLowerCase();
  if (db.users.some((u) => u.email.toLowerCase() === cleanEmail)) {
    throw new Error(dict.api.emailTaken);
  }
  const now = new Date().toISOString();
  const created: DbUserRow = {
    id: crypto.randomUUID(),
    name: payload.name.trim(),
    email: cleanEmail,
    password_plain: null, // never keep a real password in localStorage; mock login accepts any password then
    role: 'user',
    locale: payload.locale === 'en' ? 'en' : 'fr',
    is_verified: true,
    is_active: true,
    created_at: now,
    updated_at: now,
  };
  db.users.push(created);

  for (const svc of db.services.filter((s) => s.name === 'github' || s.name === 'discord')) {
    db.oauth_tokens.push({
      id: crypto.randomUUID(),
      user_id: created.id,
      service_id: svc.id,
      encrypted_access_token: `aes256gcm_${svc.name}_init`,
      encrypted_refresh_token: null,
      nonce_iv: 'iv_96b_mock',
      scopes: (svc.metadata.default_scopes ?? []).join(','),
      expires_at: null,
      revoked_at: null,
      created_at: now,
      updated_at: now,
    });
  }

  saveDb(db);
  return rowToUserProfile(created);
}

export function mockDbOidcLogin(provider: 'github' | 'google'): UserProfileResponse {
  const db = loadDb();
  const sub = `${provider}-sub-alex`;
  const existingBinding = db.oidc_accounts.find(
    (b) => b.provider === provider && b.provider_user_id === sub,
  );
  if (existingBinding) {
    const found = db.users.find((u) => u.id === existingBinding.user_id);
    if (found) return rowToUserProfile(found);
  }

  const alex = db.users.find((u) => u.id === DEFAULT_USER.id) ?? db.users[0];
  db.oidc_accounts.push({
    id: crypto.randomUUID(),
    user_id: alex.id,
    provider,
    provider_user_id: sub,
    email: alex.email,
    created_at: new Date().toISOString(),
  });
  saveDb(db);
  return rowToUserProfile(alex);
}

export function mockDbDeleteUser(userId: string): void {
  const db = loadDb();
  const ownedAreaIds = new Set(db.areas.filter((a) => a.user_id === userId).map((a) => a.id));
  db.users = db.users.filter((u) => u.id !== userId);
  db.oidc_accounts = db.oidc_accounts.filter((o) => o.user_id !== userId);
  db.oauth_tokens = db.oauth_tokens.filter((t) => t.user_id !== userId);
  db.areas = db.areas.filter((a) => a.user_id !== userId);
  db.hooks = db.hooks.filter((h) => !ownedAreaIds.has(h.area_id));
  db.execution_logs = db.execution_logs.filter((l) => !ownedAreaIds.has(l.area_id));
  saveDb(db);
}

export function mockDbListServices(userId: string): ServiceConnectionStatus[] {
  const dict = getDictionary();
  const db = loadDb();
  return db.services
    .filter((s) => s.is_enabled)
    .map((svc) => {
      const tok = db.oauth_tokens.find(
        (t) => t.user_id === userId && t.service_id === svc.id && t.revoked_at === null,
      );
      const scopes = tok?.scopes
        ? tok.scopes
          .split(',')
          .map((s) => s.trim())
          .filter(Boolean)
        : svc.metadata.default_scopes ?? [];
      return {
        service: svc.name,
        display_name: formatServiceLabel(svc.name),
        auth_type: svc.auth_type,
        connected: Boolean(tok),
        scopes,
        expires_at: tok?.expires_at ?? null,
        description: getServiceDescription(svc.name),
        account_hint: tok ? dict.api.connectedOAuthHint : dict.api.disconnectedHint,
      };
    });
}

export function mockDbSetServiceConnection(
  userId: string,
  serviceName: string,
  connect: boolean,
): ServiceConnectionStatus {
  const dict = getDictionary();
  const db = loadDb();
  const svc = db.services.find((s) => s.name === serviceName);
  if (!svc) {
    throw new Error(formatMessage(dict.api.unknownService, { service: serviceName }));
  }
  const now = new Date().toISOString();

  if (!connect) {
    for (const tok of db.oauth_tokens) {
      if (tok.user_id === userId && tok.service_id === svc.id && tok.revoked_at === null) {
        tok.revoked_at = now;
        tok.updated_at = now;
      }
    }
  } else {
    const active = db.oauth_tokens.find(
      (t) => t.user_id === userId && t.service_id === svc.id && t.revoked_at === null,
    );
    if (!active) {
      db.oauth_tokens.push({
        id: crypto.randomUUID(),
        user_id: userId,
        service_id: svc.id,
        encrypted_access_token: `aes256gcm_${svc.name}_ciphertext`,
        encrypted_refresh_token: null,
        nonce_iv: 'iv_96b_mock',
        scopes: (svc.metadata.default_scopes ?? []).join(','),
        expires_at: null,
        revoked_at: null,
        created_at: now,
        updated_at: now,
      });
    }
  }

  saveDb(db);
  return mockDbListServices(userId).find((s) => s.service === serviceName)!;
}

export function mockDbListWorkflows(userId: string): WorkflowResponse[] {
  const db = loadDb();
  return db.areas
    .filter((a) => a.user_id === userId)
    .sort((a, b) => Date.parse(b.created_at) - Date.parse(a.created_at))
    .map(rowToWorkflow);
}

export function mockDbGetWorkflow(userId: string, workflowId: string): WorkflowResponse {
  const db = loadDb();
  const area = db.areas.find((a) => a.id === workflowId && a.user_id === userId);
  if (!area) {
    throw new Error(getDictionary().api.routineNotFound);
  }
  return rowToWorkflow(area);
}

export function mockDbUpdateWorkflow(
  userId: string,
  workflowId: string,
  payload: WorkflowUpdateRequest,
): WorkflowResponse {
  const db = loadDb();
  const area = db.areas.find((a) => a.id === workflowId && a.user_id === userId);
  if (!area) {
    throw new Error(getDictionary().api.routineNotFound);
  }

  if (payload.name !== undefined) area.name = payload.name;
  if (payload.description !== undefined) area.description = payload.description;
  if (payload.enabled !== undefined) area.enabled = payload.enabled;
  if (payload.trigger !== undefined) area.trigger = payload.trigger;
  if (payload.clear_condition) {
    area.condition = null;
  } else if (payload.condition !== undefined) {
    area.condition = payload.condition;
  }
  if (payload.reactions !== undefined) area.reactions = payload.reactions;
  area.updated_at = new Date().toISOString();

  for (const h of db.hooks) {
    if (h.area_id === area.id) h.enabled = area.enabled;
  }
  saveDb(db);
  return rowToWorkflow(area);
}

export function mockDbCreateWorkflow(
  userId: string,
  payload: WorkflowCreateRequest,
): WorkflowResponse {
  const db = loadDb();
  const now = new Date().toISOString();
  const row: DbAreaRow = {
    id: crypto.randomUUID(),
    user_id: userId,
    name: payload.name,
    description: payload.description ?? '',
    enabled: payload.enabled ?? true,
    trigger: payload.trigger,
    condition: payload.condition ?? null,
    reactions: payload.reactions,
    created_at: now,
    updated_at: now,
  };
  db.areas.unshift(row);

  const trigService = db.services.find((s) => s.name === payload.trigger.service);
  db.hooks.push({
    id: crypto.randomUUID(),
    area_id: row.id,
    service_id: trigService?.id ?? 'schedule-internal',
    trigger_type:
      payload.trigger.trigger_type ??
      (payload.trigger.service === 'github' ? 'webhook' : 'poll'),
    poll_interval_sec: payload.trigger.poll_interval_sec ?? 60,
    enabled: row.enabled,
    has_webhook_secret: false,
    last_polled_at: null,
    created_at: now,
  });

  saveDb(db);
  return rowToWorkflow(row);
}

export function mockDbToggleWorkflow(userId: string, workflowId: string): WorkflowResponse {
  const dict = getDictionary();
  const db = loadDb();
  const area = db.areas.find((a) => a.id === workflowId && a.user_id === userId);
  if (!area) {
    throw new Error(dict.api.routineNotFound);
  }

  const nextEnabled = !area.enabled;
  if (nextEnabled) {
    const requiredServices = new Set<string>([
      area.trigger.service,
      ...collectWorkflowReactions(area).map((r) => r.service),
    ]);
    for (const svcName of requiredServices) {
      if (svcName === 'schedule') continue;
      const svc = db.services.find((s) => s.name === svcName);
      const hasActiveToken =
        svc &&
        db.oauth_tokens.some(
          (t) => t.user_id === userId && t.service_id === svc.id && t.revoked_at === null,
        );
      if (!hasActiveToken) {
        throw new Error(
          formatMessage(dict.api.connectServiceFirst, {
            service: formatServiceLabel(svcName),
          }),
        );
      }
    }
  }

  area.enabled = nextEnabled;
  area.updated_at = new Date().toISOString();
  for (const h of db.hooks) {
    if (h.area_id === area.id) h.enabled = nextEnabled;
  }
  saveDb(db);
  return rowToWorkflow(area);
}

export function mockDbDeleteWorkflow(userId: string, workflowId: string): void {
  const db = loadDb();
  db.areas = db.areas.filter((a) => !(a.id === workflowId && a.user_id === userId));
  db.hooks = db.hooks.filter((h) => h.area_id !== workflowId);
  db.execution_logs = db.execution_logs.filter((l) => l.area_id !== workflowId);
  saveDb(db);
}

export function mockDbPreflightWorkflow(
  userId: string,
  workflowId: string,
): PreflightReport {
  const dict = getDictionary();
  const db = loadDb();
  const area = db.areas.find((a) => a.id === workflowId && a.user_id === userId);
  if (!area) {
    return {
      ok: false,
      blocking_errors: [
        {
          code: 'INVALID_STRUCTURE',
          layer: 'structure',
          severity: 'error',
          message: dict.api.routineNotFound,
        },
      ],
      warnings: [],
      checks: [],
    };
  }

  const allReactions = collectWorkflowReactions(area);
  const requiredServices = Array.from(
    new Set([area.trigger.service, ...allReactions.map((r) => r.service)]),
  ).filter((s) => s !== 'schedule');

  const missingServices = requiredServices.filter((svcName) => {
    const svc = db.services.find((s) => s.name === svcName);
    if (!svc) return false;
    return !db.oauth_tokens.some(
      (t) => t.user_id === userId && t.service_id === svc.id && t.revoked_at === null,
    );
  });

  return {
    ok: missingServices.length === 0,
    blocking_errors: missingServices.map((svc) => ({
      code: 'CREDENTIAL_MISSING',
      layer: 'credentials',
      severity: 'error',
      service: svc,
      message: formatMessage(dict.api.missingToken, { service: svc }),
      action_hint: 'connect_service',
    })),
    warnings: [],
    checks: [
      { layer: 'structure', name: 'workflow_graph', ok: allReactions.length > 0 },
      { layer: 'catalog', name: 'strict_params', ok: true },
      {
        layer: 'credentials',
        name: 'oauth_tokens',
        ok: missingServices.length === 0,
        detail:
          missingServices.length > 0
            ? formatMessage(dict.api.notConnectedDetail, {
                services: missingServices.join(', '),
              })
            : dict.api.validTokensDetail,
      },
    ],
  };
}

function runMockWorkflow(
  userId: string,
  workflowId: string,
  dryRun: boolean,
): WorkflowRunResponse {
  const dict = getDictionary();
  const db = loadDb();
  const area = db.areas.find((a) => a.id === workflowId && a.user_id === userId);
  const now = new Date().toISOString();
  if (!area) {
    return {
      area_id: workflowId,
      log_id: null,
      dry_run: dryRun,
      status: 'failed',
      steps_count: 0,
      step_results: [],
      error_message: dict.api.routineNotFound,
      duration_ms: 15,
      executed_at: now,
    };
  }

  const allReactions = collectWorkflowReactions(area);
  const missingService = [area.trigger.service, ...allReactions.map((r) => r.service)].find(
    (svcName) => {
      if (svcName === 'schedule') return false;
      const svc = db.services.find((s) => s.name === svcName);
      if (!svc) return false;
      return !db.oauth_tokens.some(
        (t) => t.user_id === userId && t.service_id === svc.id && t.revoked_at === null,
      );
    },
  );

  const failed = Boolean(missingService);
  const duration = 64 + allReactions.length * 32;
  const errMsg = missingService
    ? formatMessage(dict.api.missingToken, { service: missingService })
    : null;

  const stepResults: StepResultItem[] = failed
    ? []
    : allReactions.map((r, i) => ({
        step_id: r.id ?? `step_${i + 1}`,
        node_type: 'reaction',
        service: r.service,
        reaction: r.reaction,
        status: 'success',
        duration_ms: 28,
      }));

  let logId: number | null = null;
  if (!dryRun) {
    logId = db.next_log_id++;
    db.execution_logs.unshift({
      id: logId,
      area_id: area.id,
      hook_id: db.hooks.find((h) => h.area_id === area.id)?.id ?? null,
      status: failed ? 'err' : 'ok',
      steps_count: stepResults.length,
      trigger_payload: { manual: true, source: area.trigger.service },
      step_results: stepResults as unknown as Record<string, unknown>[],
      error_message: errMsg,
      duration_ms: duration,
      executed_at: now,
    });
    saveDb(db);
  }

  return {
    area_id: area.id,
    log_id: logId,
    dry_run: dryRun,
    status: failed ? 'failed' : 'success',
    steps_count: stepResults.length,
    step_results: stepResults,
    error_message: errMsg,
    duration_ms: duration,
    executed_at: now,
  };
}

export function mockDbSimulateRun(userId: string, workflowId: string): WorkflowRunResponse {
  return runMockWorkflow(userId, workflowId, true);
}

export function mockDbExecuteWorkflow(userId: string, workflowId: string): WorkflowRunResponse {
  return runMockWorkflow(userId, workflowId, false);
}

export function mockDbListWorkflowLogs(
  userId: string,
  workflowId: string,
  limit = 10,
  beforeId?: number,
): ExecutionLogResponse[] {
  const db = loadDb();
  const area = db.areas.find((a) => a.id === workflowId && a.user_id === userId);
  if (!area) return [];

  return db.execution_logs
    .filter((l) => l.area_id === workflowId && (beforeId === undefined || l.id < beforeId))
    .sort((a, b) => b.id - a.id)
    .slice(0, limit)
    .map((row) => ({
      id: row.id,
      area_id: row.area_id,
      area_name: area.name,
      status: mapDbLogStatus(row.status),
      steps_count: row.steps_count,
      trigger_payload: row.trigger_payload,
      step_results: row.step_results,
      error_message: row.error_message,
      duration_ms: row.duration_ms,
      executed_at: row.executed_at,
    }));
}

export function mockDbListUserLogs(userId: string): ExecutionLogResponse[] {
  const db = loadDb();
  const areaById = new Map(
    db.areas.filter((a) => a.user_id === userId).map((a) => [a.id, a]),
  );

  return db.execution_logs
    .filter((l) => areaById.has(l.area_id))
    .sort((a, b) => Date.parse(b.executed_at) - Date.parse(a.executed_at))
    .slice(0, 25)
    .map((row) => ({
      id: row.id,
      area_id: row.area_id,
      area_name: areaById.get(row.area_id)?.name ?? getDictionary().api.defaultWorkflowName,
      status: mapDbLogStatus(row.status),
      steps_count: row.steps_count,
      trigger_payload: row.trigger_payload,
      step_results: row.step_results,
      error_message: row.error_message,
      duration_ms: row.duration_ms,
      executed_at: row.executed_at,
    }));
}

function supportedHookTypesFor(service: string): HookTriggerType[] {
  return service === 'github' ? ['poll', 'webhook'] : ['poll'];
}

function ensureMockHookRow(db: MockPostgresSchema, area: DbAreaRow): DbHookRow {
  let hook = db.hooks.find((h) => h.area_id === area.id);
  if (!hook) {
    const svc = db.services.find((s) => s.name === area.trigger.service);
    hook = {
      id: crypto.randomUUID(),
      area_id: area.id,
      service_id: svc?.id ?? 'schedule-internal',
      trigger_type: area.trigger.service === 'github' ? 'webhook' : 'poll',
      poll_interval_sec: 60,
      enabled: area.enabled,
      has_webhook_secret: false,
      last_polled_at: null,
      created_at: area.created_at,
    };
    db.hooks.push(hook);
    saveDb(db);
  }
  return hook;
}

function rowToHookResponse(hook: DbHookRow, area: DbAreaRow): HookResponse {
  const supported = supportedHookTypesFor(area.trigger.service);
  const webhookUrl = supported.includes('webhook')
    ? `/api/v1/webhooks/github/${hook.id}`
    : null;
  const nextPoll =
    hook.trigger_type === 'poll' && hook.enabled
      ? new Date(Date.now() + hook.poll_interval_sec * 1000).toISOString()
      : null;

  return {
    id: hook.id,
    area_id: area.id,
    service: area.trigger.service,
    action: area.trigger.action,
    trigger_type: hook.trigger_type,
    supported_trigger_types: supported,
    poll_interval_sec: hook.poll_interval_sec,
    enabled: hook.enabled,
    last_cursor: hook.last_cursor ?? null,
    last_polled_at: hook.last_polled_at,
    next_poll_at: nextPoll,
    consecutive_errors: 0,
    last_error_code: null,
    has_webhook_secret: Boolean(hook.has_webhook_secret),
    webhook_url: webhookUrl,
    created_at: hook.created_at,
  };
}

export function mockDbGetHook(userId: string, workflowId: string): HookResponse {
  const db = loadDb();
  const area = db.areas.find((a) => a.id === workflowId && a.user_id === userId);
  if (!area) {
    throw new Error(getDictionary().api.hookNotFound);
  }
  const hook = ensureMockHookRow(db, area);
  return rowToHookResponse(hook, area);
}

export function mockDbUpdateHook(
  userId: string,
  workflowId: string,
  payload: HookUpdateRequest,
): HookResponse {
  const dict = getDictionary();
  const db = loadDb();
  const area = db.areas.find((a) => a.id === workflowId && a.user_id === userId);
  if (!area) {
    throw new Error(dict.api.hookNotFound);
  }
  const hook = ensureMockHookRow(db, area);
  const supported = supportedHookTypesFor(area.trigger.service);

  if (payload.trigger_type) {
    if (!supported.includes(payload.trigger_type)) {
      throw new Error(
        formatMessage(dict.api.unsupportedHookMode, {
          mode: payload.trigger_type,
          service: area.trigger.service,
        }),
      );
    }
    hook.trigger_type = payload.trigger_type;
  }
  if (payload.poll_interval_sec !== undefined && payload.poll_interval_sec !== null) {
    hook.poll_interval_sec = Math.min(86_400, Math.max(10, payload.poll_interval_sec));
  }
  if (payload.enabled !== undefined && payload.enabled !== null) {
    hook.enabled = payload.enabled;
  }
  saveDb(db);
  return rowToHookResponse(hook, area);
}

export function mockDbRotateHookSecret(
  userId: string,
  workflowId: string,
): WebhookSecretRotateResponse {
  const dict = getDictionary();
  const db = loadDb();
  const area = db.areas.find((a) => a.id === workflowId && a.user_id === userId);
  if (!area) {
    throw new Error(dict.api.hookNotFound);
  }
  const supported = supportedHookTypesFor(area.trigger.service);
  if (!supported.includes('webhook')) {
    throw new Error(
      formatMessage(dict.api.webhooksUnsupported, { service: area.trigger.service }),
    );
  }
  const hook = ensureMockHookRow(db, area);
  hook.trigger_type = 'webhook';
  hook.has_webhook_secret = true;
  saveDb(db);

  const randomHex = Array.from(crypto.getRandomValues(new Uint8Array(16)))
    .map((b) => b.toString(16).padStart(2, '0'))
    .join('');

  return {
    hook_id: hook.id,
    area_id: area.id,
    webhook_url: `/api/v1/webhooks/github/${hook.id}`,
    webhook_secret: `whsec_solar_${randomHex}`,
    rotated_at: new Date().toISOString(),
  };
}

export function mockDbPollHookNow(
  userId: string,
  workflowId: string,
): HookPollNowResponse {
  const db = loadDb();
  const area = db.areas.find((a) => a.id === workflowId && a.user_id === userId);
  if (!area) {
    throw new Error(getDictionary().api.hookNotFound);
  }
  const hook = ensureMockHookRow(db, area);
  const now = new Date().toISOString();

  if (!hook.enabled || !area.enabled) {
    return {
      hook_id: hook.id,
      status: 'skipped_inactive',
      events_fetched: 0,
      events_dispatched: 0,
      events_deduplicated: 0,
      execution_log_ids: [],
    };
  }

  hook.last_polled_at = now;
  hook.last_cursor = `cur_${Date.now().toString(36)}`;
  saveDb(db);

  const run = runMockWorkflow(userId, workflowId, false);
  return {
    hook_id: hook.id,
    status: run.status === 'failed' ? 'error' : 'ok',
    events_fetched: 1,
    events_dispatched: run.status === 'failed' ? 0 : 1,
    events_deduplicated: 0,
    next_cursor: hook.last_cursor,
    execution_log_ids: run.log_id ? [run.log_id] : [],
    error_code: run.status === 'failed' ? 'CREDENTIAL_MISSING' : null,
    next_poll_at: new Date(Date.now() + hook.poll_interval_sec * 1000).toISOString(),
  };
}
