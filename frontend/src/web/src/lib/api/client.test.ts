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

const { createWorkflowRequest, fetchWorkflows } = await import('./client');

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
});
