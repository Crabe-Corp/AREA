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
  formatServiceLabel,
  getFallbackServiceCatalog,
  getServiceDescription,
} from '../../data/seedData';
import { formatMessage, getDictionary, readStoredLocale } from '../../i18n';
import type {
  AboutResponse,
  BackendSyncMode,
  CredentialCreateRequest,
  CredentialSummary,
  CredentialTestResponse,
  CredentialUpdateRequest,
  ExecutionLogResponse,
  HookPollNowResponse,
  HookResponse,
  HookUpdateRequest,
  LoginRequest,
  OAuthAuthorizeResponse,
  OAuthProviderConfigResponse,
  OAuthProviderConfigUpdate,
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
const REFRESH_TOKEN_STORAGE_KEY = 'solar_refresh_token';
const USER_STORAGE_KEY = 'solar_user_profile';
const OAUTH_PENDING_KEY = 'solar_oauth_pending';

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
    window.localStorage.removeItem(REFRESH_TOKEN_STORAGE_KEY);
  }
}

export function getStoredRefreshToken(): string | null {
  return window.localStorage.getItem(REFRESH_TOKEN_STORAGE_KEY);
}

export function setStoredRefreshToken(refreshToken: string | null): void {
  if (refreshToken) {
    window.localStorage.setItem(REFRESH_TOKEN_STORAGE_KEY, refreshToken);
  } else {
    window.localStorage.removeItem(REFRESH_TOKEN_STORAGE_KEY);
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
      report.blocking_errors[0]?.message ?? getDictionary().api.preflightFailed;
    super(firstMsg);
    this.report = report;
  }
}

// Preflight failed only on runtime infra (health/credentials): save the workflow paused instead of rejecting it.
function isInfraOnly(err: PreflightHttpError): boolean {
  return err.report.blocking_errors.every(
    (issue) => issue.layer === 'health' || issue.layer === 'credentials',
  );
}

// Only "endpoint not implemented yet" (501) or no network: a real 5xx must surface, or writes land in the mock and vanish.
function shouldFallbackToMockDb(err: unknown): boolean {
  return (err instanceof BackendUnavailableError && err.status === 501) || err instanceof TypeError;
}

let refreshInFlight: Promise<boolean> | null = null;

async function tryRefreshAccessToken(): Promise<boolean> {
  const refreshToken = getStoredRefreshToken();
  if (!refreshToken || refreshToken.startsWith('mock-') || refreshToken.length < 16) {
    return false;
  }
  try {
    const base = getApiBaseUrl();
    const res = await fetch(`${base}/api/v1/auth/refresh`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh_token: refreshToken }),
    });
    if (!res.ok) {
      if (res.status === 401) {
        setStoredToken(null);
      }
      return false;
    }
    const tokens = (await res.json()) as TokenResponse;
    setStoredToken(tokens.access_token);
    setStoredRefreshToken(tokens.refresh_token);
    return true;
  } catch {
    return false;
  }
}

async function requestJson<T>(
  path: string,
  init?: RequestInit,
  allowRefresh = true,
): Promise<T> {
  const token = getStoredToken();
  const currentUser = getStoredUser();
  const headers = new Headers(init?.headers);
  if (!headers.has('Content-Type') && init?.body) {
    headers.set('Content-Type', 'application/json');
  }
  if (token && !token.startsWith('mock-')) {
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

  if (
    response.status === 401 &&
    allowRefresh &&
    !path.startsWith('/api/v1/auth/login') &&
    !path.startsWith('/api/v1/auth/refresh')
  ) {
    // Single-flight: the backend rotates refresh tokens, so parallel 401s must share one refresh.
    refreshInFlight ??= tryRefreshAccessToken().finally(() => {
      refreshInFlight = null;
    });
    const refreshed = await refreshInFlight;
    if (refreshed) {
      return requestJson<T>(path, init, false);
    }
  }

  const dict = getDictionary();
  if (response.status >= 500) {
    throw new BackendUnavailableError(
      response.status,
      formatMessage(dict.api.endpointUnavailable, { status: response.status }),
    );
  }

  if (response.status === 422) {
    const payload = (await response.json().catch(() => null)) as
      | (PreflightReport & { detail?: string | Array<{ msg?: string }> })
      | null;
    if (payload && Array.isArray(payload.blocking_errors)) {
      throw new PreflightHttpError(payload);
    }
    const detailMessage = Array.isArray(payload?.detail)
      ? payload.detail
          .map((item) => item.msg)
          .filter((msg): msg is string => Boolean(msg))
          .join('; ')
      : payload?.detail;
    throw new Error(detailMessage || dict.api.invalidWorkflow422);
  }

  if (!response.ok) {
    const payload = (await response.json().catch(() => null)) as { detail?: string } | null;
    throw new Error(
      payload?.detail ?? formatMessage(dict.api.httpError, { status: response.status }),
    );
  }

  return (await response.json()) as T;
}

function mergeCatalogWithFallback(discovered: ServiceItem[]): ServiceItem[] {
  if (discovered.length === 0) {
    return getFallbackServiceCatalog();
  }
  const fallbackByName = new Map<string, ServiceItem>();
  for (const fallback of getFallbackServiceCatalog()) {
    fallbackByName.set(fallback.name, fallback);
  }
  return discovered.map((live) => {
    const existing = fallbackByName.get(live.name);
    if (!existing) return live;
    return {
      ...existing,
      actions: live.actions.map((a) => {
        const fbAct = existing.actions.find((x) => x.name === a.name);
        return {
          ...fbAct,
          ...a,
          description: fbAct?.description ?? a.description,
          outputFields: fbAct?.outputFields,
        };
      }),
      reactions: live.reactions.map((r) => {
        const fbReact = existing.reactions.find((x) => x.name === r.name);
        return {
          ...fbReact,
          ...r,
          description: fbReact?.description ?? r.description,
          defaultConfig: fbReact?.defaultConfig,
        };
      }),
    };
  });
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
      services: getFallbackServiceCatalog(),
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
  const dict = getDictionary();
  const locale = readStoredLocale();
  const diffMin = Math.max(0, Math.round((Date.now() - parsed) / 60_000));
  if (diffMin < 1) return dict.api.justNow;
  if (diffMin < 60) return formatMessage(dict.api.minutesAgo, { min: diffMin });
  const diffHours = Math.round(diffMin / 60);
  if (diffHours < 24) return formatMessage(dict.api.hoursAgo, { hours: diffHours });
  return new Date(parsed).toLocaleDateString(locale === 'en' ? 'en-US' : 'fr-FR', {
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
  const dict = getDictionary();
  const wf = workflowById.get(log.area_id);
  const areaName = log.area_name ?? wf?.name ?? dict.api.defaultWorkflowName;
  let summary = log.summary;
  if (!summary) {
    if (log.status === 'failed') {
      summary = log.error_message ?? formatMessage(dict.api.failedOnArea, { name: areaName });
    } else {
      const payloadTitle =
        (log.trigger_payload?.subject as string | undefined) ??
        (log.trigger_payload?.title as string | undefined);
      summary = payloadTitle
        ? `${areaName} · ${payloadTitle}`
        : formatMessage(
            log.steps_count === 1 ? dict.api.stepsCountSingle : dict.api.stepsCountPlural,
            { name: areaName, count: log.steps_count },
          );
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
    // shortcut: only the first 8 workflows' logs, upgrade to a user-wide logs endpoint when it exists.
    const batches = await Promise.allSettled(
      workflows.slice(0, 8).map((wf) =>
        requestJson<ExecutionLogResponse[]>(`/api/v1/workflows/${wf.id}/logs?limit=5`),
      ),
    );
    // One failing workflow (e.g. just deleted) must not replace real logs with mock ones.
    return batches
      .flatMap((b) => (b.status === 'fulfilled' ? b.value : []))
      .sort((a, b) => Date.parse(b.executed_at) - Date.parse(a.executed_at))
      .slice(0, 20)
      .map((row) => summarizeLog(row, byId));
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
      if (isInfraOnly(err) && payload.enabled !== false) {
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
      if (isInfraOnly(err) && payload.enabled !== false) {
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
      display_name: formatServiceLabel(srv.service),
      description: srv.description ?? getServiceDescription(srv.service),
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
  const dict = getDictionary();
  if (current.connected) {
    try {
      await requestJson(`/api/v1/services/${current.service}`, { method: 'DELETE' });
      return { ...current, connected: false, account_hint: dict.api.disconnectedHint };
    } catch (err) {
      if (!shouldFallbackToMockDb(err)) throw err;
      return mockDbSetServiceConnection(activeUserId(), current.service, false);
    }
  }

  try {
    const auth = await requestJson<OAuthAuthorizeResponse>(
      `/api/v1/services/${current.service}/authorize`,
    );
    window.localStorage.setItem(
      OAUTH_PENDING_KEY,
      JSON.stringify({ kind: 'service', target: current.service, state: auth.state }),
    );
    if (auth.authorization_url.startsWith('http') || auth.authorization_url.startsWith('/')) {
      window.location.assign(auth.authorization_url);
      return { ...current, account_hint: dict.api.oauthStartedHint };
    }
    await completeServiceOAuthCallback(current.service, 'dev', auth.state);
    return { ...current, connected: true, account_hint: dict.api.connectedOAuthHint };
  } catch (err) {
    if (!shouldFallbackToMockDb(err)) throw err;
    return mockDbSetServiceConnection(activeUserId(), current.service, true);
  }
}

export async function completeServiceOAuthCallback(
  service: string,
  code: string,
  state: string,
): Promise<void> {
  try {
    const query = new URLSearchParams({ code, state });
    await requestJson(`/api/v1/services/${service}/callback?${query.toString()}`);
  } catch (err) {
    if (!shouldFallbackToMockDb(err)) throw err;
    mockDbSetServiceConnection(activeUserId(), service, true);
  }
}

export async function fetchServiceOAuthConfig(
  service: string,
): Promise<OAuthProviderConfigResponse> {
  return requestJson<OAuthProviderConfigResponse>(
    `/api/v1/services/${encodeURIComponent(service)}/oauth-config`,
  );
}

export async function saveServiceOAuthConfig(
  service: string,
  payload: OAuthProviderConfigUpdate,
): Promise<OAuthProviderConfigResponse> {
  return requestJson<OAuthProviderConfigResponse>(
    `/api/v1/services/${encodeURIComponent(service)}/oauth-config`,
    {
      method: 'PUT',
      body: JSON.stringify(payload),
    },
  );
}

export async function saveServiceCredentials(
  service: string,
  credentials: Record<string, string>,
): Promise<{ message: string }> {
  return requestJson<{ message: string }>(
    `/api/v1/services/${encodeURIComponent(service)}/credentials`,
    {
      method: 'POST',
      body: JSON.stringify({ credentials }),
    },
  );
}

export async function listCredentials(service?: string): Promise<CredentialSummary[]> {
  const qs = service ? `?service=${encodeURIComponent(service)}` : '';
  const data = await requestJson<{ credentials: CredentialSummary[] }>(`/api/v1/credentials${qs}`);
  return data.credentials;
}

export async function createCredential(
  payload: CredentialCreateRequest,
): Promise<CredentialSummary> {
  return requestJson<CredentialSummary>('/api/v1/credentials', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function updateCredential(
  credentialId: string,
  payload: CredentialUpdateRequest,
): Promise<CredentialSummary> {
  return requestJson<CredentialSummary>(`/api/v1/credentials/${encodeURIComponent(credentialId)}`, {
    method: 'PATCH',
    body: JSON.stringify(payload),
  });
}

export async function deleteCredential(credentialId: string): Promise<{ message: string }> {
  return requestJson<{ message: string }>(`/api/v1/credentials/${encodeURIComponent(credentialId)}`, {
    method: 'DELETE',
  });
}

export async function testCredential(credentialId: string): Promise<CredentialTestResponse> {
  return requestJson<CredentialTestResponse>(
    `/api/v1/credentials/${encodeURIComponent(credentialId)}/test`,
    { method: 'POST' },
  );
}

export interface AIModelItem {
  id: string;
  display_name: string;
}

export interface AIModelListResponse {
  provider: string;
  models: AIModelItem[];
}

export async function fetchAiModelsLive(payload: {
  provider: string;
  api_key: string;
  base_url?: string;
}): Promise<AIModelListResponse> {
  return requestJson<AIModelListResponse>('/api/v1/credentials/ai/models', {
    method: 'POST',
    body: JSON.stringify(payload),
  });
}

export async function fetchAiModelsForCredential(
  credentialId: string,
): Promise<AIModelListResponse> {
  return requestJson<AIModelListResponse>(
    `/api/v1/credentials/${encodeURIComponent(credentialId)}/models`,
  );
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
    setStoredRefreshToken(tokens.refresh_token);
    const profile = await requestJson<UserProfileResponse>('/api/v1/auth/me');
    setStoredUser(profile);
    return { user: profile, simulated: false };
  } catch (err) {
    if (!shouldFallbackToMockDb(err)) {
      throw err;
    }
    const profile = mockDbLogin(payload);
    setStoredToken(`mock-jwt-${profile.id}`);
    setStoredRefreshToken(`mock-refresh-${profile.id}`);
    setStoredUser(profile);
    return { user: profile, simulated: true };
  }
}

async function generatePkcePair(): Promise<{ codeVerifier: string; codeChallenge: string }> {
  const bytes = new Uint8Array(48);
  window.crypto.getRandomValues(bytes);
  const codeVerifier = btoa(String.fromCharCode(...bytes))
    .replace(/\+/g, '-')
    .replace(/\//g, '_')
    .replace(/=+$/, '');
  const encoded = new TextEncoder().encode(codeVerifier);
  const digest = new Uint8Array(await window.crypto.subtle.digest('SHA-256', encoded));
  const codeChallenge = btoa(String.fromCharCode(...digest))
    .replace(/\+/g, '-')
    .replace(/\//g, '_')
    .replace(/=+$/, '');
  return { codeVerifier, codeChallenge };
}

export async function loginOidcUser(
  provider: 'github' | 'google',
  code?: string,
  state?: string,
  codeVerifier?: string,
): Promise<UserProfileResponse | null> {
  if (!code || !state) {
    try {
      const pkce = await generatePkcePair();
      const redirectUri = `${window.location.origin}/login`;
      const query = new URLSearchParams({
        code_challenge: pkce.codeChallenge,
        code_challenge_method: 'S256',
        redirect_uri: redirectUri,
      });
      const auth = await requestJson<OAuthAuthorizeResponse>(
        `/api/v1/auth/oidc/${provider}/authorize?${query.toString()}`,
      );
      window.localStorage.setItem(
        OAUTH_PENDING_KEY,
        JSON.stringify({
          kind: 'oidc',
          target: provider,
          state: auth.state,
          codeVerifier: pkce.codeVerifier,
          redirectUri,
        }),
      );
      window.location.assign(auth.authorization_url);
      return null;
    } catch (err) {
      if (!shouldFallbackToMockDb(err)) {
        throw err;
      }
      const profile = mockDbOidcLogin(provider);
      setStoredToken(`mock-oidc-${provider}-${profile.id}`);
      setStoredRefreshToken(`mock-refresh-${provider}-${profile.id}`);
      setStoredUser(profile);
      return profile;
    }
  }

  try {
    const query = new URLSearchParams({ code, state });
    if (codeVerifier) {
      query.set('code_verifier', codeVerifier);
    }
    const tokens = await requestJson<TokenResponse>(
      `/api/v1/auth/oidc/${provider}?${query.toString()}`,
    );
    setStoredToken(tokens.access_token);
    setStoredRefreshToken(tokens.refresh_token);
    const profile = await requestJson<UserProfileResponse>('/api/v1/auth/me');
    setStoredUser(profile);
    return profile;
  } catch (err) {
    if (!shouldFallbackToMockDb(err)) {
      throw err;
    }
    const profile = mockDbOidcLogin(provider);
    setStoredToken(`mock-oidc-${provider}-${profile.id}`);
    setStoredRefreshToken(`mock-refresh-${provider}-${profile.id}`);
    setStoredUser(profile);
    return profile;
  }
}

export async function consumeOAuthCallbackFromUrl(): Promise<{
  user?: UserProfileResponse;
  note: string;
} | null> {
  const params = new URLSearchParams(window.location.search);
  const oauthError = params.get('error');
  if (oauthError) {
    const description = params.get('error_description') || oauthError;
    window.localStorage.removeItem(OAUTH_PENDING_KEY);
    window.history.replaceState(null, '', window.location.pathname);
    throw new Error(description);
  }

  const code = params.get('code');
  const state = params.get('state');
  if (!code) return null;

  let pending: {
    kind?: string;
    target?: string;
    state?: string;
    codeVerifier?: string;
  } | null = null;
  try {
    const raw = window.localStorage.getItem(OAUTH_PENDING_KEY);
    if (raw) {
      pending = JSON.parse(raw) as {
        kind?: string;
        target?: string;
        state?: string;
        codeVerifier?: string;
      };
    }
  } catch {
    pending = null;
  } finally {
    window.localStorage.removeItem(OAUTH_PENDING_KEY);
  }

  window.history.replaceState(null, '', window.location.pathname);

  // CSRF guard: only accept a callback for a flow this browser started.
  if (!state || !pending?.state || pending.state !== state) return null;

  const dict = getDictionary();
  const explicitProvider = params.get('provider');
  if (
    explicitProvider === 'github' ||
    explicitProvider === 'google' ||
    pending?.kind === 'oidc'
  ) {
    const provider =
      explicitProvider === 'google' || pending?.target === 'google' ? 'google' : 'github';
    const user = await loginOidcUser(provider, code, state, pending?.codeVerifier);
    if (!user) return null;
    return { user, note: formatMessage(dict.api.oauthValidatedNote, { provider }) };
  }

  const service = params.get('service') ?? pending?.target ?? 'github';
  await completeServiceOAuthCallback(service, code, state);
  return { note: formatMessage(dict.api.oauthSyncedNote, { service }) };
}

export async function verifyEmailRequest(token: string): Promise<void> {
  try {
    await requestJson('/api/v1/auth/verify', {
      method: 'POST',
      body: JSON.stringify({ token }),
    });
  } catch (err) {
    if (!shouldFallbackToMockDb(err)) throw err;
  }
}

export async function resendVerificationRequest(email: string): Promise<string> {
  try {
    const res = await requestJson<{ message: string }>('/api/v1/auth/resend-verification', {
      method: 'POST',
      body: JSON.stringify({ email: email.trim() }),
    });
    return res.message;
  } catch (err) {
    if (!shouldFallbackToMockDb(err)) throw err;
    return formatMessage(getDictionary().auth.register.verificationResentNote, {
      email: email.trim(),
    });
  }
}

export async function fetchCurrentUser(): Promise<UserProfileResponse | null> {
  const token = getStoredToken();
  if (!token || token.startsWith('mock-')) {
    return getStoredUser();
  }
  try {
    const profile = await requestJson<UserProfileResponse>('/api/v1/auth/me');
    setStoredUser(profile);
    return profile;
  } catch (err) {
    if (shouldFallbackToMockDb(err)) {
      return getStoredUser();
    }
    setStoredToken(null);
    setStoredUser(null);
    return null;
  }
}

export async function registerUser(
  payload: RegisterRequest,
): Promise<{ user: UserProfileResponse | null; simulated: boolean }> {
  try {
    await requestJson('/api/v1/auth/register', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
    // The backend refuses login until the email is verified: no session yet.
    return { user: null, simulated: false };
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

export async function logoutRequest(): Promise<void> {
  const refreshToken = getStoredRefreshToken();
  setStoredToken(null);
  setStoredUser(null);
  if (!refreshToken || refreshToken.startsWith('mock-')) return;
  // Best effort: the local session is already gone, a failed revoke must not block logout.
  await requestJson('/api/v1/auth/logout', {
    method: 'POST',
    body: JSON.stringify({ refresh_token: refreshToken }),
  }, false).catch(() => undefined);
}

export async function deleteAccountRequest(): Promise<void> {
  const uid = activeUserId();
  try {
    await requestJson('/api/v1/auth/me', { method: 'DELETE' });
  } catch (err) {
    if (!shouldFallbackToMockDb(err)) throw err;
    mockDbDeleteUser(uid);
  }
  setStoredToken(null);
  setStoredUser(null);
}
