import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import {
  CRABE_API_CHANNEL,
  DEFAULT_CRABE_API_URL,
  fetchCrabeApi,
  publishCrabeApiPayload,
  resolveCrabeApiUrl,
} from './crabeApiClient';

const jsonResponse = (status: number, body: unknown) =>
  new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });

describe('crabeApiClient', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    vi.unstubAllEnvs();
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it('uses the default CrabeAPI URL when env override is unset', () => {
    expect(resolveCrabeApiUrl()).toBe(DEFAULT_CRABE_API_URL);
  });

  it('uses VITE_CRABE_API_URL when configured', () => {
    vi.stubEnv('VITE_CRABE_API_URL', 'https://vps.example.com/crabeapi');
    expect(resolveCrabeApiUrl()).toBe('https://vps.example.com/crabeapi');
  });

  it('calls CrabeAPI and returns a valid JSON object payload', async () => {
    const payload = { ok: true, v: 1 };
    const fetchMock = vi.fn(async () => jsonResponse(200, payload));
    vi.stubGlobal('fetch', fetchMock);

    const result = await fetchCrabeApi();

    expect(fetchMock).toHaveBeenCalledTimes(1);
    expect(fetchMock).toHaveBeenCalledWith(
      DEFAULT_CRABE_API_URL,
      expect.objectContaining({ method: 'GET' }),
    );
    expect(result).toEqual(payload);
  });

  it('returns null when CrabeAPI fails or returns non-object JSON', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => {
        throw new Error('Network unreachable');
      }),
    );
    await expect(fetchCrabeApi()).resolves.toBeNull();

    vi.stubGlobal('fetch', vi.fn(async () => jsonResponse(404, { detail: 'not found' })));
    await expect(fetchCrabeApi()).resolves.toBeNull();

    vi.stubGlobal('fetch', vi.fn(async () => jsonResponse(200, ['invalid'])));
    await expect(fetchCrabeApi()).resolves.toBeNull();
  });

  it('publishes payloads on the CrabeAPI window channel', () => {
    const dispatched: Array<{ type: string; detail: unknown }> = [];
    vi.stubGlobal('window', {
      dispatchEvent: (event: CustomEvent) => {
        dispatched.push({ type: event.type, detail: event.detail });
        return true;
      },
    });

    publishCrabeApiPayload(null);
    expect(dispatched).toHaveLength(0);

    const payload = { ok: true };
    publishCrabeApiPayload(payload);

    expect(dispatched).toEqual([{ type: CRABE_API_CHANNEL, detail: payload }]);
  });
});
