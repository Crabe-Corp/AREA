import {
  DEFAULT_USER,
  FALLBACK_SERVICE_CATALOG,
  INITIAL_SERVICES,
  INITIAL_WORKFLOWS,
} from '../../data/seedData';
import type {
  AboutResponse,
  BackendSyncMode,
  LoginRequest,
  OAuthAuthorizeResponse,
  RegisterRequest,
  ServiceConnectionStatus,
  ServiceItem,
  TokenResponse,
  UserProfileResponse,
  WorkflowCreateRequest,
  WorkflowResponse,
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
    return JSON.parse(raw) as UserProfileResponse;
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

class EndpointPendingError extends Error {
  constructor() {
    super('Endpoint OpenAPI en attente (HTTP 501)');
  }
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const token = getStoredToken();
  const headers = new Headers(init?.headers);
  if (!headers.has('Content-Type') && init?.body) {
    headers.set('Content-Type', 'application/json');
  }
  if (token) {
    headers.set('Authorization', `Bearer ${token}`);
  }

  const base = getApiBaseUrl();
  const response = await fetch(`${base}${path}`, {
    ...init,
    headers,
  });

  if (response.status === 501) {
    throw new EndpointPendingError();
  }

  if (!response.ok) {
    const payload = (await response.json().catch(() => null)) as { detail?: string } | null;
    throw new Error(payload?.detail ?? `Erreur HTTP ${response.status}`);
  }

  return (await response.json()) as T;
}

/* Enrichit /about.json avec le catalogue moteur local tant que les connecteurs back renvoient services=[] */
export async function fetchDiscoveryCatalog(): Promise<{
  services: ServiceItem[];
  syncMode: BackendSyncMode;
  serverTime: number | null;
  clientHost: string | null;
}> {
  try {
    const about = await requestJson<AboutResponse>('/about.json');
    const services =
      about.server.services.length > 0 ? about.server.services : FALLBACK_SERVICE_CATALOG;
    return {
      services,
      syncMode: about.server.services.length > 0 ? 'live' : 'contract-mock',
      serverTime: about.server.current_time,
      clientHost: about.client.host,
    };
  } catch {
    return {
      services: FALLBACK_SERVICE_CATALOG,
      syncMode: 'offline',
      serverTime: null,
      clientHost: null,
    };
  }
}

export async function fetchWorkflows(): Promise<{
  items: WorkflowResponse[];
  syncMode: BackendSyncMode;
}> {
  try {
    const items = await requestJson<WorkflowResponse[]>('/api/v1/workflows');
    return { items, syncMode: 'live' };
  } catch (err) {
    return {
      items: INITIAL_WORKFLOWS,
      syncMode: err instanceof EndpointPendingError ? 'contract-mock' : 'offline',
    };
  }
}

export async function createWorkflowRequest(
  payload: WorkflowCreateRequest,
): Promise<WorkflowResponse> {
  try {
    return await requestJson<WorkflowResponse>('/api/v1/workflows', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  } catch (err) {
    if (!(err instanceof EndpointPendingError) && err instanceof TypeError === false) {
      throw err;
    }
    const now = new Date().toISOString();
    return {
      id: crypto.randomUUID(),
      user_id: DEFAULT_USER.id,
      name: payload.name,
      description: payload.description ?? '',
      enabled: payload.enabled ?? true,
      pinnedHome: true,
      trigger: payload.trigger,
      condition: payload.condition ?? null,
      reactions: payload.reactions,
      created_at: now,
      updated_at: now,
    };
  }
}

export async function toggleWorkflowRequest(
  workflow: WorkflowResponse,
): Promise<WorkflowResponse> {
  try {
    return await requestJson<WorkflowResponse>(`/api/v1/workflows/${workflow.id}/toggle`, {
      method: 'POST',
    });
  } catch {
    return {
      ...workflow,
      enabled: !workflow.enabled,
      updated_at: new Date().toISOString(),
    };
  }
}

export async function deleteWorkflowRequest(workflowId: string): Promise<void> {
  try {
    await requestJson(`/api/v1/workflows/${workflowId}`, { method: 'DELETE' });
  } catch {
    return;
  }
}

export async function fetchServicesStatus(): Promise<ServiceConnectionStatus[]> {
  try {
    return await requestJson<ServiceConnectionStatus[]>('/api/v1/services');
  } catch {
    return INITIAL_SERVICES;
  }
}

export async function toggleServiceConnection(
  current: ServiceConnectionStatus,
): Promise<ServiceConnectionStatus> {
  if (current.connected) {
    try {
      await requestJson(`/api/v1/services/${current.service}`, { method: 'DELETE' });
    } catch {
      // Bascule locale lorsque l'endpoint renvoie 501 ou hors-ligne
    }
    return {
      ...current,
      connected: false,
      account_hint: 'Non connecté',
    };
  }

  try {
    const auth = await requestJson<OAuthAuthorizeResponse>(
      `/api/v1/services/${current.service}/authorize`,
    );
    if (auth.authorization_url.startsWith('http')) {
      window.open(auth.authorization_url, '_blank', 'noopener,noreferrer');
    }
  } catch {
    // Bascule locale lorsque l'endpoint renvoie 501 ou hors-ligne
  }

  return {
    ...current,
    connected: true,
    account_hint: 'alex@solar.epitech.eu',
  };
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
    if (!(err instanceof EndpointPendingError) && err instanceof TypeError === false) {
      throw err;
    }
    setStoredToken('demo-jwt-area');
    const localName = payload.email.split('@')[0] || 'Alex';
    const fallbackUser: UserProfileResponse = {
      ...DEFAULT_USER,
      name: localName.charAt(0).toUpperCase() + localName.slice(1),
      email: payload.email,
    };
    setStoredUser(fallbackUser);
    return { user: fallbackUser, simulated: true };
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
    if (!(err instanceof EndpointPendingError) && err instanceof TypeError === false) {
      throw err;
    }
    setStoredToken('demo-jwt-area');
    const createdUser: UserProfileResponse = {
      ...DEFAULT_USER,
      id: crypto.randomUUID(),
      name: payload.name,
      email: payload.email,
      locale: payload.locale ?? 'fr',
      created_at: new Date().toISOString(),
    };
    setStoredUser(createdUser);
    return { user: createdUser, simulated: true };
  }
}

export async function deleteAccountRequest(): Promise<void> {
  try {
    await requestJson('/api/v1/auth/me', { method: 'DELETE' });
  } catch {
    // Nettoyage local assuré même si DELETE /me renvoie 501 ou hors-ligne
  } finally {
    setStoredToken(null);
    setStoredUser(null);
  }
}
