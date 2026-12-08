import { useState } from 'react';
import { useI18n } from '../../i18n';
import {
  DEFAULT_SUN_CONFIG,
  SUN_PRESETS,
  type SunConfig,
  type SunPresetKey,
} from './SunBackground';

interface SunControlsProps {
  config: SunConfig;
  onChange: (next: SunConfig) => void;
}

const PRESET_KEYS = Object.keys(SUN_PRESETS) as SunPresetKey[];

export function SunControls({ config, onChange }: SunControlsProps) {
  const { dict } = useI18n();
  const [open, setOpen] = useState(false);

  return (
    <div className="sun-controls">
      {open && (
        <div className="sun-controls-panel" role="group" aria-label={dict.sun.panelTitle}>
          <div className="filter-pills">
            {PRESET_KEYS.map((key) => (
              <button
                key={key}
                type="button"
                className={`filter-pill ${config.preset === key ? 'is-active' : ''}`}
                aria-pressed={config.preset === key}
                onClick={() =>
                  onChange({
                    ...config,
                    preset: key,
                    glowIntensity: SUN_PRESETS[key].defaultGlow,
                  })
                }
              >
                {dict.sun.presets[key]}
              </button>
            ))}
          </div>

          <label className="form-label" htmlFor="sun-rotation">
            {dict.sun.rotationSpeed} · {config.rotationSpeed.toFixed(1)}×
          </label>
          <input
            id="sun-rotation"
            type="range"
            min="0"
            max="3"
            step="0.1"
            value={config.rotationSpeed}
            onChange={(e) =>
              onChange({ ...config, rotationSpeed: Number.parseFloat(e.target.value) })
            }
          />

          <label className="form-label" htmlFor="sun-glow">
            {dict.sun.glowIntensity} · {Math.round(config.glowIntensity * 100)}%
          </label>
          <input
            id="sun-glow"
            type="range"
            min="0.3"
            max="2"
            step="0.05"
            value={config.glowIntensity}
            onChange={(e) =>
              onChange({ ...config, glowIntensity: Number.parseFloat(e.target.value) })
            }
          />

          <button
            type="button"
            className="ghost-btn"
            onClick={() => onChange(DEFAULT_SUN_CONFIG)}
          >
            {dict.sun.resetBtn}
          </button>
        </div>
      )}

      <button
        type="button"
        className="icon-btn"
        aria-expanded={open}
        aria-label={dict.sun.openControlsAria}
        title={dict.sun.openControlsAria}
        onClick={() => setOpen((v) => !v)}
      >
        ☀
      </button>
    </div>
  );
}
