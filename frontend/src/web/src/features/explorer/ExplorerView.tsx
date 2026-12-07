import { useState } from 'react';
import {
  WORKFLOW_TEMPLATES,
  formatServiceLabel,
  resolveServiceIcon,
} from '../../data/seedData';
import type { WorkflowTemplate } from '../../types/api';
import { ArrowRightIcon, ServiceGlyph } from '../../components/ui/Icons';

const CATEGORIES = ['Tous', 'Tech & DevOps', 'Productivité', 'Communication'] as const;

interface ExplorerViewProps {
  onAdoptTemplate: (template: WorkflowTemplate) => void;
}

export function ExplorerView({ onAdoptTemplate }: ExplorerViewProps) {
  const [category, setCategory] = useState<string>('Tous');

  const templates =
    category === 'Tous'
      ? WORKFLOW_TEMPLATES
      : WORKFLOW_TEMPLATES.filter((tpl) => tpl.category === category);

  return (
    <section aria-label="Catalogue de modèles Solar">
      <div className="toolbar-row">
        <div className="filter-pills" role="group" aria-label="Catégories">
          {CATEGORIES.map((cat) => (
            <button
              key={cat}
              type="button"
              className={`filter-pill ${category === cat ? 'is-active' : ''}`}
              onClick={() => setCategory(cat)}
            >
              {cat}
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
                <span className="meta-chip">{tpl.category}</span>
              </div>
              <div>
                <h3 className="routine-title">{tpl.name}</h3>
                <p className="routine-trigger" style={{ marginTop: 4 }}>
                  {tpl.description}
                </p>
                <div className="routine-chain" style={{ marginTop: 10 }}>
                  <span>{formatServiceLabel(tpl.trigger.service)}</span>
                  <span className="chain-arrow">
                    <ArrowRightIcon />
                  </span>
                  <span>
                    {tpl.reactions.map((r) => formatServiceLabel(r.service)).join(', ')}
                  </span>
                </div>
              </div>
            </div>

            <button
              type="button"
              className="secondary-btn"
              onClick={() => onAdoptTemplate(tpl)}
            >
              Utiliser ce modèle
            </button>
          </article>
        ))}
      </div>
    </section>
  );
}
