import { StatusBadge } from '../../components/ui/StatusBadge';
import { useI18n } from '../../i18n';
import type { AccessibilityPrefs, FontScale, ThemeMode } from '../../types/api';

interface AccessibilityViewProps {
  theme: ThemeMode;
  a11y: AccessibilityPrefs;
  onToggleTheme: () => void;
  onUpdateA11y: (patch: Partial<AccessibilityPrefs>) => void;
}

const FONT_SCALE_VALUES: FontScale[] = ['100', '115', '130'];

export function AccessibilityView({
  theme,
  a11y,
  onToggleTheme,
  onUpdateA11y,
}: AccessibilityViewProps) {
  const { dict } = useI18n();
  const a = dict.accessibility;

  return (
    <div className="page-stack">
      <section className="outlined-card" aria-labelledby="a11y-controls-title">
        <div className="section-header-row">
          <div>
            <span className="builder-step-tag">{a.controlsTag}</span>
            <h2 id="a11y-controls-title" className="section-title">
              {a.controlsTitle}
            </h2>
          </div>
          <StatusBadge status="success" />
        </div>

        <p className="routine-trigger">{a.controlsIntro}</p>

        <div className="toolbar-row" style={{ marginTop: 16, marginBottom: 16 }}>
          <div className="filter-pills" role="group" aria-label={a.fontScaleGroupAria}>
            {FONT_SCALE_VALUES.map((val) => (
              <button
                key={val}
                type="button"
                className={`filter-pill ${a11y.fontScale === val ? 'is-active' : ''}`}
                aria-pressed={a11y.fontScale === val}
                onClick={() => onUpdateA11y({ fontScale: val })}
              >
                {a.fontScales[val]}
              </button>
            ))}
          </div>

          <button type="button" className="secondary-btn" onClick={onToggleTheme}>
            {theme === 'light' ? a.switchToDarkBtn : a.switchToLightBtn}
          </button>
        </div>

        <div className="setting-toggle-row">
          <div>
            <h3 className="routine-title">{a.reducedMotionTitle}</h3>
            <p className="form-hint">{a.reducedMotionHint}</p>
          </div>
          <button
            type="button"
            role="switch"
            aria-checked={a11y.reducedMotion}
            aria-label={a.reducedMotionAria}
            className={`switch-btn ${a11y.reducedMotion ? 'is-on' : ''}`}
            onClick={() => onUpdateA11y({ reducedMotion: !a11y.reducedMotion })}
          >
            <span className="switch-track">
              <span className="switch-thumb" />
            </span>
          </button>
        </div>

        <div className="setting-toggle-row">
          <div>
            <h3 className="routine-title">{a.highContrastTitle}</h3>
            <p className="form-hint">{a.highContrastHint}</p>
          </div>
          <button
            type="button"
            role="switch"
            aria-checked={a11y.highContrastBorders}
            aria-label={a.highContrastAria}
            className={`switch-btn ${a11y.highContrastBorders ? 'is-on' : ''}`}
            onClick={() =>
              onUpdateA11y({ highContrastBorders: !a11y.highContrastBorders })
            }
          >
            <span className="switch-track">
              <span className="switch-thumb" />
            </span>
          </button>
        </div>
      </section>

      <article className="legal-article" aria-labelledby="a11y-statement-title">
        <span className="builder-step-tag">{a.statementTag}</span>
        <h2 id="a11y-statement-title">{a.statementTitle}</h2>
        <p>{a.statementIntro}</p>

        <h3>{a.sec1Title}</h3>
        <ul>
          <li>{a.sec1Bullet1}</li>
          <li>{a.sec1Bullet2}</li>
        </ul>

        <h3>{a.sec2Title}</h3>
        <div className="data-table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th scope="col">{a.table.role}</th>
                <th scope="col">{a.table.light}</th>
                <th scope="col">{a.table.dark}</th>
                <th scope="col">{a.table.ratio}</th>
                <th scope="col">{a.table.compliance}</th>
              </tr>
            </thead>
            <tbody>
              {a.contrasts.map((row) => (
                <tr key={row.role}>
                  <td>
                    <strong>{row.role}</strong>
                  </td>
                  <td>
                    <span className="swatch-dot" style={{ backgroundColor: row.light }} />
                    <code>{row.light}</code>
                  </td>
                  <td>
                    <span className="swatch-dot" style={{ backgroundColor: row.dark }} />
                    <code>{row.dark}</code>
                  </td>
                  <td>{row.ratio}</td>
                  <td>{row.criterion}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <h3>{a.sec3Title}</h3>
        <ul>
          {a.sec3Bullets.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>

        <h3>{a.sec4Title}</h3>
        <p>{a.sec4Text}</p>
      </article>
    </div>
  );
}
