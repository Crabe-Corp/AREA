export type SunPresetKey = 'classic' | 'blueGiant' | 'redDwarf' | 'eclipse';

export interface SunPresetSpec {
  id: SunPresetKey;
  colors: {
    dark: string;
    mid: string;
    bright: string;
    hot: string;
    corona: string;
    ember: string;
  };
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
}

export const DEFAULT_SUN_CONFIG: SunConfig = {
  preset: 'classic',
  rotationSpeed: 1.0,
  glowIntensity: 1.0,
};

