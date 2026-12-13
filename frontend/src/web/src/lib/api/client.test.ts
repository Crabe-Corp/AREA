import { beforeEach, describe, expect, it, vi } from 'vitest';

const store = new Map<string, string>();
vi.stubGlobal('window', {
  localStorage: {
    getItem: (k: string) => store.get(k) ?? null,
    setItem: (k: string, v: string) => void store.set(k, v),
    removeItem: (k: string) => void store.delete(k),
  },
  navigator: { language: 'fr-FR' },
});

const {
  completeServiceOAuthCallback,
  createWorkflowRequest,
  fetchCurrentUser,
  fetchWorkflows,
  resendVerificationRequest,
  verifyEmailRequest,
} = await import('./client');

const json = (status: number, body: unknown) =>
  new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } });

beforeEach(() => {
  store.clear();
  vi.restoreAllMocks();
});

describe('requestJson', () => {
  it('surfaces a real 5xx on a write instead of saving to the mock DB', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => json(500, { detail: 'db down' })));
    await expect(
      createWorkflowRequest({ name: 'x' } as Parameters<typeof createWorkflowRequest>[0]),
    ).rejects.toThrow();
    expect(store.has('solar_mock_postgres_v1')).toBe(false);
  });

  it('falls back to the mock DB when the endpoint is not implemented (501)', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => json(501, {})));
    const res = await fetchWorkflows();
    expect(res.fromBackend).toBe(false);
  });

  it('refreshes once on 401 and replays the request', async () => {
    store.set('solar_access_token', 'old');
    store.set('solar_refresh_token', 'a-real-refresh-token-1234');
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(json(401, {}))
      .mockResolvedValueOnce(json(200, { access_token: 'new', refresh_token: 'r2-long-enough-123' }))
      .mockResolvedValueOnce(json(200, []));
    vi.stubGlobal('fetch', fetchMock);

    const res = await fetchWorkflows();

    expect(res).toEqual({ items: [], fromBackend: true });
    expect(fetchMock).toHaveBeenCalledTimes(3);
    expect(fetchMock.mock.calls[1][0]).toContain('/api/v1/auth/refresh');
    expect(fetchMock.mock.calls[2][1].headers.get('Authorization')).toBe('Bearer new');
  });

  it('shares one refresh between parallel 401s', async () => {
    store.set('solar_access_token', 'old');
    store.set('solar_refresh_token', 'a-real-refresh-token-1234');
    let refreshCalls = 0;
    vi.stubGlobal(
      'fetch',
      vi.fn(async (url: string, init?: RequestInit) => {
        if (url.includes('/auth/refresh')) {
          refreshCalls += 1;
          await new Promise((r) => setTimeout(r, 10));
          return json(200, { access_token: 'new', refresh_token: 'r2-long-enough-123' });
        }
        const auth = new Headers(init?.headers).get('Authorization');
        return auth === 'Bearer new' ? json(200, []) : json(401, {});
      }),
    );

    const results = await Promise.all([fetchWorkflows(), fetchWorkflows(), fetchWorkflows()]);

    expect(refreshCalls).toBe(1);
    expect(results.every((r) => r.fromBackend)).toBe(true);
  });

  it('calls POST /api/v1/auth/verify and /resend-verification with expected payloads', async () => {
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(json(200, { message: 'Email verified successfully.' }))
      .mockResolvedValueOnce(json(200, { message: 'Verification link sent.' }));
    vi.stubGlobal('fetch', fetchMock);

    await verifyEmailRequest('aaaaaaaaaaaaaaaa');
    const msg = await resendVerificationRequest('lucas@epitech.eu');

    expect(fetchMock.mock.calls[0][0]).toContain('/api/v1/auth/verify');
    expect(fetchMock.mock.calls[0][1].body).toBe(JSON.stringify({ token: 'aaaaaaaaaaaaaaaa' }));
    expect(fetchMock.mock.calls[1][0]).toContain('/api/v1/auth/resend-verification');
    expect(msg).toBe('Verification link sent.');
  });

  it('syncs /api/v1/auth/me and clears expired session when refresh returns 401', async () => {
    store.set('solar_access_token', 'expired-jwt');
    store.set('solar_refresh_token', 'expired-refresh-token-1234');
    store.set(
      'solar_user_profile',
      JSON.stringify({ id: 'u1', name: 'Alex', email: 'a@b.c', role: 'user', locale: 'fr', is_verified: true, created_at: '' }),
    );
    const fetchMock = vi
      .fn()
      .mockResolvedValueOnce(json(401, {}))
      .mockResolvedValueOnce(json(401, {}));
    vi.stubGlobal('fetch', fetchMock);

    const profile = await fetchCurrentUser();

    expect(profile).toBeNull();
    expect(store.has('solar_access_token')).toBe(false);
    expect(store.has('solar_refresh_token')).toBe(false);
  });

  it('forwards OAuth2 service callback code and state to backend /services/{service}/callback', async () => {
    const fetchMock = vi.fn<(url: string) => Promise<Response>>(async () =>
      json(200, { message: "Service 'github' connected successfully." }),
    );
    vi.stubGlobal('fetch', fetchMock);

    await completeServiceOAuthCallback('github', 'gh_code_123', 'csrf_state_xyz');

    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(fetchMock.mock.calls[0][0]).toContain(
      '/api/v1/services/github/callback?code=gh_code_123&state=csrf_state_xyz',
    );
  });
});
