import { useEffect, useRef, useState } from 'react';
import { useI18n } from '../../i18n';
import {
  DEFAULT_SUN_CONFIG,
  SUN_PRESETS,
  type SunConfig,
  type SunPresetKey,
} from './sunPresets';

interface SunControlsProps {
  config: SunConfig;
  onChange: (next: SunConfig) => void;
}

const PRESET_KEYS = Object.keys(SUN_PRESETS) as SunPresetKey[];

function SunGlyph() {
  return (
    <svg
      width="18"
      height="18"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
    >
      <circle cx="12" cy="12" r="4.2" />
      <path d="M12 2.5v2.2M12 19.3v2.2M4.93 4.93l1.56 1.56M17.51 17.51l1.56 1.56M2.5 12h2.2M19.3 12h2.2M4.93 19.07l1.56-1.56M17.51 6.49l1.56-1.56" />
    </svg>
  );
}

export function SunControls({ config, onChange }: SunControlsProps) {
  const { dict } = useI18n();
  const [open, setOpen] = useState(false);
  const rootRef = useRef<HTMLDivElement>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (!open) return undefined;
    const handlePointerDown = (event: MouseEvent) => {
      if (rootRef.current && !rootRef.current.contains(event.target as Node)) {
        setOpen(false);
      }
    };
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        setOpen(false);
        triggerRef.current?.focus();
      }
    };
    document.addEventListener('mousedown', handlePointerDown);
    document.addEventListener('keydown', handleKeyDown);
    return () => {
      document.removeEventListener('mousedown', handlePointerDown);
      document.removeEventListener('keydown', handleKeyDown);
    };
  }, [open]);

  return (
    <div ref={rootRef} className="sun-controls">
      <div
        className="sun-controls-panel"
        data-state={open ? 'open' : 'closed'}
        role="group"
        aria-label={dict.sun.panelTitle}
        aria-hidden={!open}
        inert={!open}
      >
        <div className="sun-controls-header">
          <span className="sun-controls-title">{dict.sun.panelTitle}</span>
          <button
            type="button"
            className="sun-reset-link"
            onClick={() => onChange(DEFAULT_SUN_CONFIG)}
          >
            {dict.sun.resetBtn}
          </button>
        </div>

        <div className="sun-preset-grid">
          {PRESET_KEYS.map((key) => {
            const spec = SUN_PRESETS[key];
            const isActive = !config.customColor && config.preset === key;
            return (
              <button
                key={key}
                type="button"
                className={`sun-preset-btn ${isActive ? 'is-active' : ''}`}
                aria-pressed={isActive}
                onClick={() =>
                  onChange({
                    ...config,
                    preset: key,
                    glowIntensity: spec.defaultGlow,
                    customColor: null,
                    customColors: null,
                  })
                }
              >
                <span
                  className="sun-preset-swatch"
                  style={{
                    background:
                      key === 'eclipse'
                        ? `radial-gradient(circle, #06060b 48%, ${spec.colors.bright} 76%, ${spec.colors.corona} 100%)`
                        : `radial-gradient(circle at 35% 35%, ${spec.colors.hot}, ${spec.colors.bright} 55%, ${spec.colors.mid} 100%)`,
                  }}
                  aria-hidden="true"
                />
                <span>{dict.sun.presets[key]}</span>
              </button>
            );
          })}
        </div>

        <div className="sun-slider-group">
          <div className="sun-slider-row">
            <label className="form-label" htmlFor="sun-rotation">
              {dict.sun.rotationSpeed}
            </label>
            <span className="sun-slider-value">{config.rotationSpeed.toFixed(1)}×</span>
          </div>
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
        </div>

        <div className="sun-slider-group">
          <div className="sun-slider-row">
            <label className="form-label" htmlFor="sun-glow">
              {dict.sun.glowIntensity}
            </label>
            <span className="sun-slider-value">
              {Math.round(config.glowIntensity * 100)}%
            </span>
          </div>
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
        </div>
      </div>

      <button
        ref={triggerRef}
        type="button"
        className={`icon-btn sun-trigger-btn ${open ? 'is-open' : ''}`}
        aria-expanded={open}
        aria-label={dict.sun.openControlsAria}
        title={dict.sun.openControlsAria}
        onClick={() => setOpen((v) => !v)}
      >
        <SunGlyph />
      </button>
    </div>
  );
}
