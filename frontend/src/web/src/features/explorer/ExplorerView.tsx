import { useMemo, useState } from 'react';
import { ArrowRightIcon, ServiceGlyph } from '../../components/ui/Icons';
import {
  formatServiceLabel,
  getWorkflowTemplates,
  resolveServiceIcon,
} from '../../data/seedData';
import { useI18n } from '../../i18n';
import type { TemplateCategoryKey, WorkflowTemplate } from '../../types/api';

type CategoryFilter = 'all' | TemplateCategoryKey;

const CATEGORY_KEYS: CategoryFilter[] = ['all', 'tech', 'productivity', 'communication'];

interface ExplorerViewProps {
  onAdoptTemplate: (template: WorkflowTemplate) => void;
}

export function ExplorerView({ onAdoptTemplate }: ExplorerViewProps) {
  const { dict, locale } = useI18n();
  const [category, setCategory] = useState<CategoryFilter>('all');

  const allTemplates = useMemo(() => getWorkflowTemplates(locale), [locale]);
  const templates =
    category === 'all'
      ? allTemplates
      : allTemplates.filter((tpl) => tpl.category === category);

  return (
    <section aria-label={dict.explorer.sectionAria}>
      <div className="toolbar-row">
        <div className="filter-pills" role="group" aria-label={dict.explorer.categoriesAria}>
          {CATEGORY_KEYS.map((cat) => (
            <button
              key={cat}
              type="button"
              className={`filter-pill ${category === cat ? 'is-active' : ''}`}
              onClick={() => setCategory(cat)}
            >
              {dict.explorer.categories[cat]}
            </button>
          ))}
        </div>
      </div>

      <div className="cards-grid">
        {templates.map((tpl) => (
          <article key={tpl.id} className="catalog-card">
            <div className="catalog-card-top">
              <div className="catalog-header">
                <div className="icon-badge">
                  <ServiceGlyph name={resolveServiceIcon(tpl.trigger.service)} />
                </div>
                <span className="meta-chip">{dict.explorer.categories[tpl.category]}</span>
              </div>
              <div>
                <h3 className="routine-title">{tpl.name}</h3>
                <p className="routine-trigger" style={{ marginTop: 4 }}>
                  {tpl.description}
                </p>
                <div className="routine-chain" style={{ marginTop: 10 }}>
                  <span>{formatServiceLabel(tpl.trigger.service, locale)}</span>
                  <span className="chain-arrow">
                    <ArrowRightIcon />
                  </span>
                  <span>
                    {tpl.reactions
                      .map((r) => formatServiceLabel(r.service, locale))
                      .join(', ')}
                  </span>
                </div>
              </div>
            </div>

            <button
              type="button"
              className="secondary-btn"
              onClick={() => onAdoptTemplate(tpl)}
            >
              {dict.explorer.useTemplateBtn}
            </button>
          </article>
        ))}
      </div>
    </section>
  );
}
