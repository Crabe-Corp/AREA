import * as THREE from 'three';

export type SunPresetKey = 'classic' | 'blueGiant' | 'redDwarf' | 'eclipse';

export interface SunPresetColors {
  dark: string;
  mid: string;
  bright: string;
  hot: string;
  corona: string;
  ember: string;
}

export interface SunPresetSpec {
  id: SunPresetKey;
  colors: SunPresetColors;
  eclipse: number;
  defaultGlow: number;
}

export const SUN_PRESETS: Record<SunPresetKey, SunPresetSpec> = {
  classic: {
    id: 'classic',
    colors: {
      dark: '#3b0702',
      mid: '#d93800',
      bright: '#ff9d1c',
      hot: '#fff6cc',
      corona: '#ff6a00',
      ember: '#ffb74d',
    },
    eclipse: 0.0,
    defaultGlow: 1.0,
  },
  blueGiant: {
    id: 'blueGiant',
    colors: {
      dark: '#040d2b',
      mid: '#0c4ab8',
      bright: '#38bdf8',
      hot: '#f0f9ff',
      corona: '#3b82f6',
      ember: '#7dd3fc',
    },
    eclipse: 0.0,
    defaultGlow: 1.15,
  },
  redDwarf: {
    id: 'redDwarf',
    colors: {
      dark: '#1a0202',
      mid: '#7f1108',
      bright: '#e11d48',
      hot: '#fda4af',
      corona: '#dc2626',
      ember: '#fb7185',
    },
    eclipse: 0.0,
    defaultGlow: 0.9,
  },
  eclipse: {
    id: 'eclipse',
    colors: {
      dark: '#020205',
      mid: '#090910',
      bright: '#f59e0b',
      hot: '#ffffff',
      corona: '#fbbf24',
      ember: '#fde68a',
    },
    eclipse: 1.0,
    defaultGlow: 1.35,
  },
};

export interface SunConfig {
  preset: SunPresetKey;
  rotationSpeed: number;
  glowIntensity: number;
  /** Couleur hexadécimale dynamique (ex. "#22c55e") pilotée par le backend. Null = utilise le preset. */
  customColor?: string | null;
  /** Surcharge fine optionnelle des 6 tons du plasma depuis le backend. */
  customColors?: Partial<SunPresetColors> | null;
}

export interface BackendSunThemePayload {
  preset?: SunPresetKey;
  color?: string | null;
  colors?: Partial<SunPresetColors> | null;
  glowIntensity?: number;
  rotationSpeed?: number;
}

export const SUN_THEME_EVENT = 'area:sun-theme';

export const DEFAULT_SUN_CONFIG: SunConfig = {
  preset: 'classic',
  rotationSpeed: 1.0,
  glowIntensity: 1.0,
  customColor: null,
  customColors: null,
};

/**
 * Génère automatiquement une palette solaire complète (6 tons cohérents)
 * à partir d'une seule couleur hexadécimale envoyée par le backend.
 */
export function buildSunPaletteFromHex(hexColor: string): SunPresetColors {
  const base = new THREE.Color(hexColor);
  const hsl = { h: 0, s: 0, l: 0 };
  base.getHSL(hsl);

  const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
  const makeHex = (hShift: number, sMult: number, lVal: number) => {
    const c = new THREE.Color().setHSL(
      (hsl.h + hShift + 1) % 1,
      clamp01(hsl.s * sMult),
      clamp01(lVal),
    );
    return `#${c.getHexString()}`;
  };

  return {
    dark: makeHex(-0.03, 0.95, Math.min(0.12, hsl.l * 0.25)),
    mid: makeHex(-0.015, 1.0, clamp01(hsl.l * 0.72)),
    bright: `#${base.getHexString()}`,
    hot: makeHex(0.02, Math.max(0.25, hsl.s * 0.5), Math.max(0.88, hsl.l + 0.35)),
    corona: makeHex(0.0, 1.0, clamp01(hsl.l * 0.95)),
    ember: makeHex(0.015, 0.9, clamp01(hsl.l + 0.16)),
  };
}

/**
 * Résout la palette finale (preset + éventuelle couleur dynamique du backend).
 */
export function resolveSunPalette(config: SunConfig): {
  colors: SunPresetColors;
  eclipse: number;
} {
  const presetSpec = SUN_PRESETS[config.preset] ?? SUN_PRESETS.classic;
  const generated =
    config.customColor && /^#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})$/.test(config.customColor.trim())
      ? buildSunPaletteFromHex(config.customColor.trim())
      : presetSpec.colors;

  return {
    colors: config.customColors ? { ...generated, ...config.customColors } : generated,
    eclipse: presetSpec.eclipse,
  };
}

/**
 * Helper simple pour piloter la couleur/preset du soleil depuis n'importe quelle réponse backend
 * (API REST, WebSocket, SSE, etc.).
 */
export function applyBackendSunTheme(payload: BackendSunThemePayload): void {
  window.dispatchEvent(new CustomEvent<BackendSunThemePayload>(SUN_THEME_EVENT, { detail: payload }));
}

export const SUN_UI_CSS_VARS = [
  '--color-primary',
  '--color-on-primary',
  '--color-primary-container',
  '--color-on-primary-container',
  '--color-outline-soft',
  '--color-outline',
  '--color-secondary-text',
  '--color-bg',
  '--color-surface',
  '--sun-accent',
  '--sun-accent-soft',
  '--sun-accent-border',
  '--sun-accent-text',
] as const;

/**
 * Dérive des tokens CSS en mode Soleil 3D :
 * primaire noir profond + accents solaires contrastés (AA/AAA) adaptés au soleil actif.
 */
export function deriveUiColorsFromSun(
  config: SunConfig,
  theme: 'light' | 'dark',
): Partial<Record<(typeof SUN_UI_CSS_VARS)[number], string>> {
  const { colors } = resolveSunPalette(config);
  const accent = new THREE.Color(colors.bright);
  const hsl = { h: 0, s: 0, l: 0 };
  accent.getHSL(hsl);

  const clamp01 = (v: number) => Math.max(0, Math.min(1, v));
  const sat = Math.max(0.58, Math.min(0.92, hsl.s || 0.72));
  const toHex = (s: number, l: number) =>
    `#${new THREE.Color().setHSL(hsl.h, clamp01(s), clamp01(l)).getHexString()}`;

  const brightColor = new THREE.Color().setHSL(
    hsl.h,
    clamp01(sat * 0.9),
    theme === 'dark' ? 0.64 : 0.42,
  );
  const r = Math.round(brightColor.r * 255);
  const g = Math.round(brightColor.g * 255);
  const b = Math.round(brightColor.b * 255);

  if (theme === 'dark') {
    return {
      '--color-primary': '#0a0a0d',
      '--color-on-primary': '#f8f8fa',
      '--color-primary-container': '#15151a',
      '--color-on-primary-container': toHex(sat * 0.92, 0.74),
      '--color-outline': `rgba(${r}, ${g}, ${b}, 0.62)`,
      '--color-outline-soft': `rgba(${r}, ${g}, ${b}, 0.28)`,
      '--color-secondary-text': toHex(sat * 0.14, 0.72),
      '--color-bg': '#050507',
      '--color-surface': '#0e0e12',
      '--sun-accent': toHex(sat * 0.92, 0.66),
      '--sun-accent-soft': `rgba(${r}, ${g}, ${b}, 0.16)`,
      '--sun-accent-border': `rgba(${r}, ${g}, ${b}, 0.45)`,
      '--sun-accent-text': '#0a0a0d',
    };
  }

  return {
    '--color-primary': '#0a0a0d',
    '--color-on-primary': '#ffffff',
    '--color-primary-container': '#141418',
    '--color-on-primary-container': '#ffffff',
    '--color-outline': `rgba(${r}, ${g}, ${b}, 0.56)`,
    '--color-outline-soft': `rgba(${r}, ${g}, ${b}, 0.28)`,
    '--sun-accent': toHex(sat * 0.88, 0.4),
    '--sun-accent-soft': `rgba(${r}, ${g}, ${b}, 0.12)`,
    '--sun-accent-border': `rgba(${r}, ${g}, ${b}, 0.42)`,
    '--sun-accent-text': '#ffffff',
  };
}
