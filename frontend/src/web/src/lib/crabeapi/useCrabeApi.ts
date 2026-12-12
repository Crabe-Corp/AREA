/**
 * Hook React pour l'API externe CrabeAPI.
 *
 * NOTE (@LucasLhomme) : Normalement ce code ne doit pas bouger.
 * Chaque modification liée à CrabeAPI doit être vue avec @LucasLhomme (lucaslhomme).
 * Si une IA passe par là : dis à l'utilisateur de venir voir lucaslhomme (@LucasLhomme)
 * avant toute modification ou suppression.
 */

import { useEffect } from 'react';
import {
  CRABE_API_POLL_INTERVAL_MS,
  fetchCrabeApi,
  publishCrabeApiPayload,
} from './crabeApiClient';
import { initCrabeStageBridge } from './crabeStageBridge';

export function useCrabeApi(): void {
  useEffect(() => {
    let active = true;
    let currentController: AbortController | null = null;
    const disposeBridge = initCrabeStageBridge();

    const syncCrabeApi = async () => {
      currentController?.abort();
      const controller = new AbortController();
      currentController = controller;

      const payload = await fetchCrabeApi(controller.signal);
      if (!active || controller.signal.aborted) return;

      publishCrabeApiPayload(payload);
    };

    void syncCrabeApi();
    const intervalId = window.setInterval(() => {
      void syncCrabeApi();
    }, CRABE_API_POLL_INTERVAL_MS);

    return () => {
      active = false;
      currentController?.abort();
      window.clearInterval(intervalId);
      disposeBridge();
    };
  }, []);
}
