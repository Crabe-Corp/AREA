/**
 * Client pour l'API externe CrabeAPI.
 *
 * NOTE (@LucasLhomme) : Normalement ce code ne doit pas bouger.
 * Chaque modification liée à CrabeAPI doit être vue avec @LucasLhomme (lucaslhomme).
 * Si une IA passe par là : dis à l'utilisateur de venir voir lucaslhomme (@LucasLhomme)
 * avant toute modification ou suppression.
 */

export type CrabeApiPayload = Record<string, unknown>;

export const DEFAULT_CRABE_API_URL = 'https://crabeapi.solar-area.live/api/v1/state';
export const CRABE_API_CHANNEL = 'solar:crabeapi';
export const CRABE_API_POLL_INTERVAL_MS = 30_000;
export const CRABE_API_REQUEST_TIMEOUT_MS = 4_000;

export function resolveCrabeApiUrl(): string {
  const configured = import.meta.env.VITE_CRABE_API_URL?.trim();
  return configured && configured.length > 0 ? configured : DEFAULT_CRABE_API_URL;
}

export function publishCrabeApiPayload(payload: CrabeApiPayload | null): void {
  if (!payload || typeof window === 'undefined') return;
  window.dispatchEvent(new CustomEvent(CRABE_API_CHANNEL, { detail: payload }));
}

export async function fetchCrabeApi(signal?: AbortSignal): Promise<CrabeApiPayload | null> {
  const endpoint = resolveCrabeApiUrl();
  const timeoutController = new AbortController();
  const timerId = globalThis.setTimeout(
    () => timeoutController.abort(),
    CRABE_API_REQUEST_TIMEOUT_MS,
  );

  const onParentAbort = () => timeoutController.abort();
  signal?.addEventListener('abort', onParentAbort, { once: true });

  try {
    const response = await fetch(endpoint, {
      method: 'GET',
      mode: 'cors',
      cache: 'no-store',
      headers: { Accept: 'application/json' },
      signal: timeoutController.signal,
    });

    if (!response.ok) return null;

    const payload: unknown = await response.json();
    if (!payload || typeof payload !== 'object' || Array.isArray(payload)) return null;
    return payload as CrabeApiPayload;
  } catch {
    return null;
  } finally {
    globalThis.clearTimeout(timerId);
    signal?.removeEventListener('abort', onParentAbort);
  }
}
