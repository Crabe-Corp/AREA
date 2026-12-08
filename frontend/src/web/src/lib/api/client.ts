import {
  mockDbCreateWorkflow,
  mockDbDeleteUser,
  mockDbDeleteWorkflow,
  mockDbExecuteWorkflow,
  mockDbGetHook,
  mockDbGetWorkflow,
  mockDbListServices,
  mockDbListUserLogs,
  mockDbListWorkflowLogs,
  mockDbListWorkflows,
  mockDbLogin,
  mockDbOidcLogin,
  mockDbPollHookNow,
  mockDbPreflightWorkflow,
  mockDbRegister,
  mockDbRotateHookSecret,
  mockDbSetServiceConnection,
  mockDbSimulateRun,
  mockDbToggleWorkflow,
  mockDbUpdateHook,
  mockDbUpdateWorkflow,
  resetMockDatabase,
} from '../../data/mockDatabase';
import {
  DEFAULT_USER,
  FALLBACK_SERVICE_CATALOG,
  SERVICE_DESCRIPTIONS,
} from '../../data/seedData';
import type {
  AboutResponse,
  BackendSyncMode,
  ExecutionLogResponse,
  HookPollNowResponse,
  HookResponse,
  HookUpdateRequest,
  LoginRequest,
  OAuthAuthorizeResponse,
  PreflightReport,
  RegisterRequest,
  ServiceConnectionStatus,
  ServiceItem,
  TokenResponse,
  UserProfileResponse,
  WebhookSecretRotateResponse,
  WorkflowCreateRequest,
  WorkflowResponse,
  WorkflowRunResponse,
  WorkflowUpdateRequest,
} from '../../types/api';

const ENV_API_BASE = (import.meta.env.VITE_API_BASE_URL as string | undefined) ?? '';
const API_BASE_STORAGE_KEY = 'solar_api_base_url';
const TOKEN_STORAGE_KEY = 'solar_access_token';
const USER_STORAGE_KEY = 'solar_user_profile';

export function getApiBaseUrl(): string {
  return window.localStorage.getItem(API_BASE_STORAGE_KEY) ?? ENV_API_BASE;
}

export function setApiBaseUrl(url: string): void {
  const clean = url.trim().replace(/\/+$/, '');
  if (clean) {
    window.localStorage.setItem(API_BASE_STORAGE_KEY, clean);
  } else {
    window.localStorage.removeItem(API_BASE_STORAGE_KEY);
  }
}

export function getStoredToken(): string | null {
  return window.localStorage.getItem(TOKEN_STORAGE_KEY);
}

export function setStoredToken(token: string | null): void {
  if (token) {
    window.localStorage.setItem(TOKEN_STORAGE_KEY, token);
  } else {
    window.localStorage.removeItem(TOKEN_STORAGE_KEY);
  }
}

export function getStoredUser(): UserProfileResponse | null {
  const raw = window.localStorage.getItem(USER_STORAGE_KEY);
  if (!raw) return DEFAULT_USER;
  if (raw === 'logged_out') return null;
  try {
    const parsed = JSON.parse(raw) as UserProfileResponse;
    if (parsed.id === '00000000-0000-4000-8000-000000000001') {
      return { ...parsed, id: DEFAULT_USER.id };
    }
    return parsed;
  } catch {
    return DEFAULT_USER;
  }
}

export function setStoredUser(user: UserProfileResponse | null): void {
  if (!user) {
    window.localStorage.setItem(USER_STORAGE_KEY, 'logged_out');
  } else {
    window.localStorage.setItem(USER_STORAGE_KEY, JSON.stringify(user));
  }
}

function activeUserId(): string {
  return getStoredUser()?.id ?? DEFAULT_USER.id;
}

class BackendUnavailableError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

class PreflightHttpError extends Error {
  report: PreflightReport;
  constructor(report: PreflightReport) {
    const firstMsg =
      report.blocking_errors[0]?.message ?? 'La validation pré-vol du workflow a échoué.';
    super(firstMsg);
    this.report = report;
  }
}

function shouldFallbackToMockDb(err: unknown): boolean {
  return err instanceof BackendUnavailableError || err instanceof TypeError;
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const token = getStoredToken();
  const currentUser = getStoredUser();
  const headers = new Headers(init?.headers);
  if (!headers.has('Content-Type') && init?.body) {
    headers.set('Content-Type', 'application/json');
  }
  if (token) {
    headers.set('Authorization', `Bearer ${token}`);
  }
  if (currentUser?.id) {
    headers.set('X-User-Id', currentUser.id);
  }

  const base = getApiBaseUrl();
  const response = await fetch(`${base}${path}`, {
    ...init,
    headers,
  });

  if (response.status >= 500) {
    throw new BackendUnavailableError(
      response.status,
      `Endpoint indisponible ou en attente (HTTP ${response.status})`,
    );
  }

  if (response.status === 422) {
    const payload = (await response.json().catch(() => null)) as
      | (PreflightReport & { detail?: string })
      | null;
    if (payload && Array.isArray(payload.blocking_errors)) {
      throw new PreflightHttpError(payload);
    }
    throw new Error(payload?.detail ?? 'Données du workflow invalides (HTTP 422).');
  }

  if (!response.ok) {
    const payload = (await response.json().catch(() => null)) as { detail?: string } | null;
    throw new Error(payload?.detail ?? `Erreur HTTP ${response.status}`);
  }

  return (await response.json()) as T;
}

function mergeCatalogWithFallback(discovered: ServiceItem[]): ServiceItem[] {
  const byName = new Map<string, ServiceItem>();
  for (const fallback of FALLBACK_SERVICE_CATALOG) {
    byName.set(fallback.name, fallback);
  }
  for (const live of discovered) {
    const existing = byName.get(live.name);
    if (!existing) {
      byName.set(live.name, live);
      continue;
    }
    byName.set(live.name, {
      ...existing,
      actions: live.actions.map((a) => {
        const fbAct = existing.actions.find((x) => x.name === a.name);
        return { ...fbAct, ...a, outputFields: fbAct?.outputFields };
      }),
      reactions: live.reactions.map((r) => {
        const fbReact = existing.reactions.find((x) => x.name === r.name);
        return { ...fbReact, ...r, defaultConfig: fbReact?.defaultConfig };
      }),
    });
  }
  return Array.from(byName.values());
}

export async function fetchDiscoveryCatalog(): Promise<{
  services: ServiceItem[];
  syncMode: BackendSyncMode;
  serverTime: number | null;
  clientHost: string | null;
  healthChecks: Record<string, string> | null;
}> {
  try {
    const [about, health] = await Promise.all([
      requestJson<AboutResponse>('/about.json'),
      requestJson<{ status: string; checks?: Record<string, string> }>('/health'),
    ]);

    let dbReachable = false;
    try {
      await requestJson<WorkflowResponse[]>('/api/v1/workflows');
      dbReachable = true;
    } catch {
      dbReachable = false;
    }

    return {
      services: mergeCatalogWithFallback(about.server.services),
      syncMode: dbReachable ? 'live-db' : 'live-seed',
      serverTime: about.server.current_time,
      clientHost: about.client.host,
      healthChecks: health.checks ?? null,
    };
  } catch {
    return {
      services: FALLBACK_SERVICE_CATALOG,
      syncMode: 'offline',
      serverTime: null,
      clientHost: null,
      healthChecks: null,
    };
  }
}

export async function fetchWorkflows(): Promise<{
  items: WorkflowResponse[];
  fromBackend: boolean;
}> {
  try {
    const items = await requestJson<WorkflowResponse[]>('/api/v1/workflows');
    return { items, fromBackend: true };
  } catch (err) {
    if (!shouldFallbackToMockDb(err)) {
      throw err;
    }
    return { items: mockDbListWorkflows(activeUserId()), fromBackend: false };
  }
}

function formatLogTimestamp(isoOrLabel: string): string {
  const parsed = Date.parse(isoOrLabel);
  if (Number.isNaN(parsed)) return isoOrLabel;
  const diffMin = Math.max(0, Math.round((Date.now() - parsed) / 60_000));
  if (diffMin < 1) return "À l'instant";
  if (diffMin < 60) return `Il y a ${diffMin} min`;
  const diffHours = Math.round(diffMin / 60);
  if (diffHours < 24) return `Il y a ${diffHours} h`;
  return new Date(parsed).toLocaleDateString('fr-FR', {
    day: '2-digit',
    month: 'short',
    hour: '2-digit',
    minute: '2-digit',
  });
}

function summarizeLog(
  log: ExecutionLogResponse,
  workflowById: Map<string, WorkflowResponse>,
): ExecutionLogResponse {
  const wf = workflowById.get(log.area_id);
  const areaName = log.area_name ?? wf?.name ?? 'Workflow Solar';
  let summary = log.summary;
  if (!summary) {
    if (log.status === 'failed') {
      summary = log.error_message ?? `Échec sur « ${areaName} »`;
    } else {
      const payloadTitle =
        (log.trigger_payload?.subject as string | undefined) ??
        (log.trigger_payload?.title as string | undefined);
      summary = payloadTitle
        ? `${areaName} · ${payloadTitle}`
        : `${areaName} (${log.steps_count} étape${log.steps_count > 1 ? 's' : ''})`;
    }
  }
  return {
    ...log,
    area_name: areaName,
    summary,
    executed_at: formatLogTimestamp(log.executed_at),
  };
}

export async function fetchExecutionLogs(
  workflows: WorkflowResponse[],
  fromBackend = false,
): Promise<ExecutionLogResponse[]> {
  const byId = new Map(workflows.map((w) => [w.id, w]));

  if (fromBackend && workflows.length > 0) {
    try {
      const batches = await Promise.all(
        workflows.slice(0, 8).map((wf) =>
          requestJson<ExecutionLogResponse[]>(`/api/v1/workflows/${wf.id}/logs?limit=5`),
        ),
      );
      const merged = batches
        .flat()
        .sort((a, b) => Date.parse(b.executed_at) - Date.parse(a.executed_at));
      return merged.slice(0, 20).map((row) => summarizeLog(row, byId));
    } catch {
      // Bascule sur la table execution_logs mockée
    }
  }

  return mockDbListUserLogs(activeUserId()).map((row) => summarizeLog(row, byId));
}

export async function createWorkflowRequest(
  payload: WorkflowCreateRequest,
): Promise<{ workflow: WorkflowResponse; pausedFallback: boolean }> {
  try {
    const created = await requestJson<WorkflowResponse>('/api/v1/workflows', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
    return { workflow: created, pausedFallback: false };
  } catch (err) {
    if (err instanceof PreflightHttpError) {
      const onlyRuntimeInfraIssues = err.report.blocking_errors.every(
        (issue) => issue.layer === 'health' || issue.layer === 'credentials',
      );
      if (onlyRuntimeInfraIssues && payload.enabled !== false) {
        const draftCreated = await requestJson<WorkflowResponse>('/api/v1/workflows', {
          method: 'POST',
          body: JSON.stringify({ ...payload, enabled: false }),
        });
        return { workflow: draftCreated, pausedFallback: true };
      }
      throw err;
    }
    if (shouldFallbackToMockDb(err)) {
      return {
        workflow: mockDbCreateWorkflow(activeUserId(), payload),
        pausedFallback: false,
      };
    }
    throw err;
  }
}

export async function getWorkflowRequest(workflowId: string): Promise<WorkflowResponse> {
  try {
    return await requestJson<WorkflowResponse>(`/api/v1/workflows/${workflowId}`);
  } catch (err) {
    if (shouldFallbackToMockDb(err)) {
      return mockDbGetWorkflow(activeUserId(), workflowId);
    }
    throw err;
  }
}

export async function updateWorkflowRequest(
  workflowId: string,
  payload: WorkflowUpdateRequest,
): Promise<{ workflow: WorkflowResponse; pausedFallback: boolean }> {
  try {
    const updated = await requestJson<WorkflowResponse>(`/api/v1/workflows/${workflowId}`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    });
    return { workflow: updated, pausedFallback: false };
  } catch (err) {
    if (err instanceof PreflightHttpError) {
      const onlyRuntimeInfraIssues = err.report.blocking_errors.every(
        (issue) => issue.layer === 'health' || issue.layer === 'credentials',
      );
      if (onlyRuntimeInfraIssues && payload.enabled !== false) {
        const paused = await requestJson<WorkflowResponse>(`/api/v1/workflows/${workflowId}`, {
          method: 'PATCH',
          body: JSON.stringify({ ...payload, enabled: false }),
        });
        return { workflow: paused, pausedFallback: true };
      }
      throw err;
    }
    if (shouldFallbackToMockDb(err)) {
      return {
        workflow: mockDbUpdateWorkflow(activeUserId(), workflowId, payload),
        pausedFallback: false,
      };
    }
    throw err;
  }
}

export async function preflightDraftRequest(
  payload: WorkflowCreateRequest,
): Promise<PreflightReport> {
  try {
    return await requestJson<PreflightReport>('/api/v1/workflows/preflight?verify_live=false', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  } catch (err) {
    if (shouldFallbackToMockDb(err)) {
      return { ok: true, blocking_errors: [], warnings: [] };
    }
    throw err;
  }
}

export async function preflightWorkflowRequest(
  workflowId: string,
  verifyLive = true,
): Promise<PreflightReport> {
  try {
    return await requestJson<PreflightReport>(
      `/api/v1/workflows/${workflowId}/preflight?verify_live=${verifyLive}`,
      { method: 'POST' },
    );
  } catch (err) {
    if (shouldFallbackToMockDb(err)) {
      return mockDbPreflightWorkflow(activeUserId(), workflowId);
    }
    throw err;
  }
}

export async function dryRunWorkflowRequest(
  workflowId: string,
): Promise<WorkflowRunResponse> {
  try {
    return await requestJson<WorkflowRunResponse>(
      `/api/v1/workflows/${workflowId}/dry-run`,
      {
        method: 'POST',
        body: JSON.stringify({}),
      },
    );
  } catch (err) {
    if (shouldFallbackToMockDb(err)) {
      return mockDbSimulateRun(activeUserId(), workflowId);
    }
    throw err;
  }
}

export async function executeWorkflowRequest(
  workflowId: string,
  triggerPayload: Record<string, unknown> = {},
): Promise<WorkflowRunResponse> {
  try {
    return await requestJson<WorkflowRunResponse>(
      `/api/v1/workflows/${workflowId}/execute`,
      {
        method: 'POST',
        body: JSON.stringify({ trigger_payload: triggerPayload }),
      },
    );
  } catch (err) {
    if (shouldFallbackToMockDb(err)) {
      return mockDbExecuteWorkflow(activeUserId(), workflowId);
    }
    throw err;
  }
}

export async function fetchWorkflowLogsRequest(
  workflow: WorkflowResponse,
  limit = 8,
  beforeId?: number,
): Promise<ExecutionLogResponse[]> {
  const byId = new Map([[workflow.id, workflow]]);
  try {
    const query = new URLSearchParams({ limit: String(limit) });
    if (beforeId !== undefined) {
      query.set('before_id', String(beforeId));
    }
    const rows = await requestJson<ExecutionLogResponse[]>(
      `/api/v1/workflows/${workflow.id}/logs?${query.toString()}`,
    );
    return rows.map((r) => summarizeLog(r, byId));
  } catch (err) {
    if (shouldFallbackToMockDb(err)) {
      return mockDbListWorkflowLogs(activeUserId(), workflow.id, limit, beforeId).map((r) =>
        summarizeLog(r, byId),
      );
    }
    throw err;
  }
}

export async function toggleWorkflowRequest(
  workflow: WorkflowResponse,
): Promise<WorkflowResponse> {
  try {
    return await requestJson<WorkflowResponse>(`/api/v1/workflows/${workflow.id}/toggle`, {
      method: 'POST',
    });
  } catch (err) {
    if (shouldFallbackToMockDb(err)) {
      return mockDbToggleWorkflow(activeUserId(), workflow.id);
    }
    throw err;
  }
}

export async function deleteWorkflowRequest(workflowId: string): Promise<void> {
  try {
    await requestJson(`/api/v1/workflows/${workflowId}`, { method: 'DELETE' });
  } catch (err) {
    if (shouldFallbackToMockDb(err)) {
      mockDbDeleteWorkflow(activeUserId(), workflowId);
      return;
    }
    throw err;
  }
}

export async function getWorkflowHookRequest(workflowId: string): Promise<HookResponse> {
  try {
    return await requestJson<HookResponse>(`/api/v1/workflows/${workflowId}/hook`);
  } catch (err) {
    if (shouldFallbackToMockDb(err)) {
      return mockDbGetHook(activeUserId(), workflowId);
    }
    throw err;
  }
}

export async function updateWorkflowHookRequest(
  workflowId: string,
  payload: HookUpdateRequest,
): Promise<HookResponse> {
  try {
    return await requestJson<HookResponse>(`/api/v1/workflows/${workflowId}/hook`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    });
  } catch (err) {
    if (shouldFallbackToMockDb(err)) {
      return mockDbUpdateHook(activeUserId(), workflowId, payload);
    }
    throw err;
  }
}

export async function rotateWebhookSecretRequest(
  workflowId: string,
): Promise<WebhookSecretRotateResponse> {
  try {
    return await requestJson<WebhookSecretRotateResponse>(
      `/api/v1/workflows/${workflowId}/hook/rotate-secret`,
      { method: 'POST' },
    );
  } catch (err) {
    if (shouldFallbackToMockDb(err)) {
      return mockDbRotateHookSecret(activeUserId(), workflowId);
    }
    throw err;
  }
}

export async function pollWorkflowHookNowRequest(
  workflowId: string,
): Promise<HookPollNowResponse> {
  try {
    return await requestJson<HookPollNowResponse>(
      `/api/v1/workflows/${workflowId}/hook/poll-now`,
      { method: 'POST' },
    );
  } catch (err) {
    if (shouldFallbackToMockDb(err)) {
      return mockDbPollHookNow(activeUserId(), workflowId);
    }
    throw err;
  }
}

export async function resetBackendSeedRequest(): Promise<Record<string, number>> {
  return resetMockDatabase();
}

export async function fetchServicesStatus(): Promise<ServiceConnectionStatus[]> {
  try {
    const items = await requestJson<ServiceConnectionStatus[]>('/api/v1/services');
    return items.map((srv) => ({
      ...srv,
      description: srv.description ?? SERVICE_DESCRIPTIONS[srv.service],
    }));
  } catch (err) {
    if (!shouldFallbackToMockDb(err)) {
      throw err;
    }
    return mockDbListServices(activeUserId());
  }
}

export async function toggleServiceConnection(
  current: ServiceConnectionStatus,
): Promise<ServiceConnectionStatus> {
  if (current.connected) {
    try {
      await requestJson(`/api/v1/services/${current.service}`, { method: 'DELETE' });
      return { ...current, connected: false, account_hint: 'Non connecté' };
    } catch (err) {
      if (!shouldFallbackToMockDb(err)) throw err;
      return mockDbSetServiceConnection(activeUserId(), current.service, false);
    }
  }

  try {
    const auth = await requestJson<OAuthAuthorizeResponse>(
      `/api/v1/services/${current.service}/authorize`,
    );
    if (auth.authorization_url.startsWith('http')) {
      window.open(auth.authorization_url, '_blank', 'noopener,noreferrer');
    }
    return { ...current, connected: true, account_hint: 'Connecté' };
  } catch (err) {
    if (!shouldFallbackToMockDb(err)) throw err;
    return mockDbSetServiceConnection(activeUserId(), current.service, true);
  }
}

export async function loginUser(
  payload: LoginRequest,
): Promise<{ user: UserProfileResponse; simulated: boolean }> {
  try {
    const tokens = await requestJson<TokenResponse>('/api/v1/auth/login', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
    setStoredToken(tokens.access_token);
    const profile = await requestJson<UserProfileResponse>('/api/v1/auth/me');
    setStoredUser(profile);
    return { user: profile, simulated: false };
  } catch (err) {
    if (!shouldFallbackToMockDb(err)) {
      throw err;
    }
    const profile = mockDbLogin(payload);
    setStoredToken(`mock-jwt-${profile.id}`);
    setStoredUser(profile);
    return { user: profile, simulated: true };
  }
}

export async function loginOidcUser(
  provider: 'github' | 'google',
): Promise<UserProfileResponse> {
  try {
    const tokens = await requestJson<TokenResponse>(
      `/api/v1/auth/oidc/${provider}?code=dev&state=solar`,
    );
    setStoredToken(tokens.access_token);
    const profile = await requestJson<UserProfileResponse>('/api/v1/auth/me');
    setStoredUser(profile);
    return profile;
  } catch (err) {
    if (!shouldFallbackToMockDb(err)) {
      throw err;
    }
    const profile = mockDbOidcLogin(provider);
    setStoredToken(`mock-oidc-${provider}-${profile.id}`);
    setStoredUser(profile);
    return profile;
  }
}

export async function registerUser(
  payload: RegisterRequest,
): Promise<{ user: UserProfileResponse; simulated: boolean }> {
  try {
    await requestJson('/api/v1/auth/register', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
    return await loginUser({ email: payload.email, password: payload.password });
  } catch (err) {
    if (!shouldFallbackToMockDb(err)) {
      throw err;
    }
    const profile = mockDbRegister(payload);
    setStoredToken(`mock-jwt-${profile.id}`);
    setStoredUser(profile);
    return { user: profile, simulated: true };
  }
}

export async function deleteAccountRequest(): Promise<void> {
  const uid = activeUserId();
  try {
    await requestJson('/api/v1/auth/me', { method: 'DELETE' });
  } catch {
    mockDbDeleteUser(uid);
  } finally {
    setStoredToken(null);
    setStoredUser(null);
  }
}
