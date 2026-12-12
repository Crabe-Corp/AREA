import type * as ThreeNamespace from 'three';
import {
  CRABE_API_CHANNEL,
  resolveCrabeApiUrl,
  type CrabeApiPayload,
} from './crabeApiClient';

export interface CrabeStageHandle {
  THREE: typeof ThreeNamespace;
  scene: ThreeNamespace.Scene;
  camera: ThreeNamespace.PerspectiveCamera;
  renderer: ThreeNamespace.WebGLRenderer;
  sunGroup: ThreeNamespace.Group;
  sunMesh: ThreeNamespace.Mesh;
  coronaMesh: ThreeNamespace.Mesh;
  setFrameHook: (hook: ((delta: number, elapsed: number) => void) | null) => void;
  setCameraOverride: (enabled: boolean) => void;
}

export interface CrabeStageContext extends CrabeStageHandle {
  apiOrigin: string;
  setUiBlackout: (enabled: boolean) => void;
  setSunTheme: (detail: Record<string, unknown>) => void;
}

interface CrabeRemoteModule {
  mount: (ctx: CrabeStageContext, state: CrabeApiPayload) => void | Promise<void>;
  update?: (state: CrabeApiPayload) => void;
  destroy?: () => void;
}

let activeStage: CrabeStageHandle | null = null;
let latestPayload: CrabeApiPayload | null = null;
let activeBundleUrl: string | null = null;
let activeModule: CrabeRemoteModule | null = null;
let loadingBundleUrl: string | null = null;
let bridgeBound = false;

function getAllowedApiOrigin(): string {
  try {
    return new URL(resolveCrabeApiUrl()).origin;
  } catch {
    return '';
  }
}

function resolveAllowedBundleUrl(payload: CrabeApiPayload | null): string | null {
  if (!payload) return null;
  const act = typeof payload.act === 'number' ? payload.act : 0;
  const rawUrl = typeof payload.bundleUrl === 'string' ? payload.bundleUrl.trim() : '';
  if (act <= 0 || !rawUrl) return null;

  try {
    const parsed = new URL(rawUrl, resolveCrabeApiUrl());
    const allowedOrigin = getAllowedApiOrigin();
    if (!allowedOrigin || parsed.origin !== allowedOrigin) return null;
    return parsed.href;
  } catch {
    return null;
  }
}

function setUiBlackout(enabled: boolean): void {
  if (typeof document === 'undefined') return;
  if (enabled) {
    document.documentElement.setAttribute('data-crabe-blackout', 'true');
  } else {
    document.documentElement.removeAttribute('data-crabe-blackout');
  }
}

function setSunTheme(detail: Record<string, unknown>): void {
  if (typeof window === 'undefined') return;
  window.dispatchEvent(new CustomEvent('solar:sun-theme', { detail }));
}

function teardownActiveModule(): void {
  try {
    activeModule?.destroy?.();
  } catch {
    // Nettoyage silencieux du module distant
  }
  activeModule = null;
  activeBundleUrl = null;
  loadingBundleUrl = null;
  activeStage?.setFrameHook(null);
  activeStage?.setCameraOverride(false);
  setUiBlackout(false);
}

async function syncRemoteModule(): Promise<void> {
  const targetUrl = resolveAllowedBundleUrl(latestPayload);
  if (!activeStage || !targetUrl || !latestPayload) {
    if (activeModule) teardownActiveModule();
    return;
  }

  if (activeModule && activeBundleUrl === targetUrl) {
    try {
      activeModule.update?.(latestPayload);
    } catch {
      // Erreur distante isolée pour ne jamais impacter AREA
    }
    return;
  }

  if (loadingBundleUrl === targetUrl) return;
  if (activeModule) teardownActiveModule();

  loadingBundleUrl = targetUrl;
  const stageSnapshot = activeStage;

  try {
    const imported = (await import(/* @vite-ignore */ targetUrl)) as Partial<CrabeRemoteModule>;
    if (loadingBundleUrl !== targetUrl || activeStage !== stageSnapshot) return;
    if (typeof imported.mount !== 'function') return;

    const mod: CrabeRemoteModule = {
      mount: imported.mount,
      update: imported.update,
      destroy: imported.destroy,
    };

    const ctx: CrabeStageContext = {
      ...stageSnapshot,
      apiOrigin: getAllowedApiOrigin(),
      setUiBlackout,
      setSunTheme,
    };

    activeModule = mod;
    activeBundleUrl = targetUrl;
    loadingBundleUrl = null;

    await mod.mount(ctx, latestPayload);
  } catch {
    if (loadingBundleUrl === targetUrl) {
      loadingBundleUrl = null;
    }
  }
}

export function registerCrabeStage(stage: CrabeStageHandle): () => void {
  activeStage = stage;
  void syncRemoteModule();
  return () => {
    if (activeStage === stage) {
      teardownActiveModule();
      activeStage = null;
    }
  };
}

export function initCrabeStageBridge(): () => void {
  if (typeof window === 'undefined' || bridgeBound) return () => undefined;
  bridgeBound = true;

  const onPayload = (event: Event) => {
    const customEvent = event as CustomEvent<CrabeApiPayload>;
    if (!customEvent.detail || typeof customEvent.detail !== 'object') return;
    latestPayload = customEvent.detail;
    void syncRemoteModule();
  };

  window.addEventListener(CRABE_API_CHANNEL, onPayload);
  return () => {
    window.removeEventListener(CRABE_API_CHANNEL, onPayload);
    bridgeBound = false;
    teardownActiveModule();
  };
}
