import type { KeyboardEvent } from 'react';
import { useI18n } from '../../i18n';
import type { AppRoute } from '../../types/api';

interface LegalViewProps {
  section: 'cgu' | 'confidentialite';
  onNavigate: (route: AppRoute) => void;
}

export function LegalView({ section, onNavigate }: LegalViewProps) {
  const { dict } = useI18n();
  const l = dict.legal;

  function handleTabKeyDown(e: KeyboardEvent<HTMLDivElement>) {
    if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight' && e.key !== 'Home' && e.key !== 'End') {
      return;
    }
    e.preventDefault();
    const next: 'cgu' | 'confidentialite' =
      e.key === 'Home'
        ? 'cgu'
        : e.key === 'End'
          ? 'confidentialite'
          : section === 'cgu'
            ? 'confidentialite'
            : 'cgu';
    onNavigate(next);
    const targetId = next === 'cgu' ? 'legal-tab-cgu' : 'legal-tab-privacy';
    requestAnimationFrame(() => document.getElementById(targetId)?.focus());
  }

  return (
    <div className="page-stack">
      <div className="toolbar-row" style={{ marginBottom: 0 }}>
        <div
          className="filter-pills"
          role="tablist"
          aria-label={l.tabsAria}
          onKeyDown={handleTabKeyDown}
        >
          <button
            id="legal-tab-cgu"
            type="button"
            role="tab"
            tabIndex={section === 'cgu' ? 0 : -1}
            aria-selected={section === 'cgu'}
            aria-controls="legal-panel-cgu"
            className={`filter-pill ${section === 'cgu' ? 'is-active' : ''}`}
            onClick={() => onNavigate('cgu')}
          >
            {l.cguTab}
          </button>
          <button
            id="legal-tab-privacy"
            type="button"
            role="tab"
            tabIndex={section === 'confidentialite' ? 0 : -1}
            aria-selected={section === 'confidentialite'}
            aria-controls="legal-panel-privacy"
            className={`filter-pill ${section === 'confidentialite' ? 'is-active' : ''}`}
            onClick={() => onNavigate('confidentialite')}
          >
            {l.privacyTab}
          </button>
        </div>
      </div>

      {section === 'cgu' ? (
        <article
          id="legal-panel-cgu"
          role="tabpanel"
          className="legal-article"
          aria-labelledby="legal-tab-cgu"
        >
          <span className="builder-step-tag">{l.cgu.tag}</span>
          <h2 id="cgu-doc-title">{l.cgu.title}</h2>

          <h3>{l.cgu.sec1Title}</h3>
          <p>{l.cgu.sec1Text}</p>

          <h3>{l.cgu.sec2Title}</h3>
          <ul>
            {l.cgu.sec2Bullets.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>

          <h3>{l.cgu.sec3Title}</h3>
          <ul>
            {l.cgu.sec3Bullets.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>

          <h3>{l.cgu.sec4Title}</h3>
          <p>{l.cgu.sec4Text}</p>

          <h3>{l.cgu.sec5Title}</h3>
          <ul>
            {l.cgu.sec5Bullets.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </article>
      ) : (
        <article
          id="legal-panel-privacy"
          role="tabpanel"
          className="legal-article"
          aria-labelledby="legal-tab-privacy"
        >
          <span className="builder-step-tag">{l.privacy.tag}</span>
          <h2 id="privacy-doc-title">{l.privacy.title}</h2>
          <p>{l.privacy.intro}</p>

          <h3>{l.privacy.sec1Title}</h3>
          <div className="data-table-wrap">
            <table className="data-table">
              <thead>
                <tr>
                  <th scope="col">{l.privacy.table.category}</th>
                  <th scope="col">{l.privacy.table.fields}</th>
                  <th scope="col">{l.privacy.table.purpose}</th>
                  <th scope="col">{l.privacy.table.retention}</th>
                </tr>
              </thead>
              <tbody>
                {l.privacy.inventory.map((item) => (
                  <tr key={item.category}>
                    <td>
                      <strong>{item.category}</strong>
                    </td>
                    <td>{item.fields}</td>
                    <td>{item.purpose}</td>
                    <td>{item.retention}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <h3>{l.privacy.sec2Title}</h3>
          <ul>
            {l.privacy.sec2Bullets.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>

          <h3>{l.privacy.sec3Title}</h3>
          <p>{l.privacy.sec3Text}</p>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12, marginTop: 8 }}>
            <button
              type="button"
              className="primary-btn"
              onClick={() => onNavigate('settings')}
            >
              {l.privacy.openGdprToolsBtn}
            </button>
          </div>
        </article>
      )}
    </div>
  );
}
