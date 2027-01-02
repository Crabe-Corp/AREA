import { useMemo, useState } from 'react';
import { BrandLogo } from '../../components/ui/BrandLogo';
import { formatServiceLabel } from '../../data/seedData';
import { useI18n } from '../../i18n';
import type { ServiceItem } from '../../types/api';

interface NodePickerDrawerProps {
  title?: string;
  width?: number;
  services: ServiceItem[];
  triggerServices?: ServiceItem[];
  allowCondition?: boolean;
  initialService?: string | null;
  onSelectCondition?: () => void;
  onSelectTrigger?: (service: string, action: string) => void;
  onSelectAction: (service: string, reaction: string, defaultConfig?: Record<string, unknown>) => void;
  onClose: () => void;
}

export function NodePickerDrawer({
  title = 'What happens next?',
  width,
  services,
  triggerServices = [],
  allowCondition = true,
  initialService = null,
  onSelectCondition,
  onSelectTrigger,
  onSelectAction,
  onClose,
}: NodePickerDrawerProps) {
  const { locale } = useI18n();
  const [search, setSearch] = useState('');
  const [pickedServiceName, setPickedServiceName] = useState<string | null>(initialService);
  const [pickedTriggerServiceName, setPickedTriggerServiceName] = useState<string | null>(null);

  const activeService = useMemo(
    () => (pickedServiceName ? services.find((s) => s.name === pickedServiceName) ?? null : null),
    [pickedServiceName, services],
  );
  const activeTriggerService = useMemo(
    () =>
      pickedTriggerServiceName
        ? triggerServices.find((s) => s.name === pickedTriggerServiceName) ?? null
        : null,
    [pickedTriggerServiceName, triggerServices],
  );

  const q = search.trim().toLowerCase();

  const filteredTriggerServices = useMemo(
    () =>
      triggerServices.filter((s) => {
        if (s.actions.length === 0) return false;
        if (!q) return true;
        return (
          s.name.toLowerCase().includes(q) ||
          formatServiceLabel(s.name, locale).toLowerCase().includes(q) ||
          s.actions.some(
            (a) => a.name.toLowerCase().includes(q) || a.description.toLowerCase().includes(q),
          )
        );
      }),
    [locale, q, triggerServices],
  );

  const matchingFlatActions = useMemo(() => {
    if (!q || activeService) return [];
    const results: Array<{
      service: string;
      serviceLabel: string;
      reaction: string;
      description: string;
      defaultConfig?: Record<string, unknown>;
    }> = [];
    for (const srv of services) {
      if (srv.name === 'ai') continue;
      const srvLabel = formatServiceLabel(srv.name, locale);
      for (const react of srv.reactions) {
        if (
          srv.name.toLowerCase().includes(q) ||
          srvLabel.toLowerCase().includes(q) ||
          react.name.toLowerCase().includes(q) ||
          react.description.toLowerCase().includes(q)
        ) {
          results.push({
            service: srv.name,
            serviceLabel: srvLabel,
            reaction: react.name,
            description: react.description,
            defaultConfig: react.defaultConfig,
          });
        }
      }
    }
    return results;
  }, [activeService, locale, q, services]);

  const appServices = useMemo(
    () =>
      services.filter((s) => {
        if (s.name === 'ai' || s.reactions.length === 0) return false;
        if (!q) return true;
        return (
          s.name.toLowerCase().includes(q) ||
          formatServiceLabel(s.name, locale).toLowerCase().includes(q)
        );
      }),
    [locale, q, services],
  );

  const showAiAgent = !q || 'ai agent llm gemini claude openai'.includes(q);
  const showCondition =
    allowCondition && (!q || 'if else condition branch filter logique'.includes(q));

  return (
    <aside
      className="agent-slot-drawer"
      style={width ? { width } : undefined}
      aria-label={title}
    >
      <div className="agent-slot-drawer-head">
        <div className="agent-slot-drawer-title">
          {(activeService || activeTriggerService) && (
            <button
              type="button"
              className="agent-drawer-back"
              aria-label="Retour aux applications"
              onClick={() => {
                setPickedServiceName(null);
                setPickedTriggerServiceName(null);
                setSearch('');
              }}
            >
              ←
            </button>
          )}
          <h3>
            {activeService
              ? formatServiceLabel(activeService.name, locale)
              : activeTriggerService
                ? formatServiceLabel(activeTriggerService.name, locale)
                : title}
          </h3>
        </div>
        <button type="button" className="agent-tool-remove" aria-label="Fermer" onClick={onClose}>
          ×
        </button>
      </div>

      <div className="agent-slot-search-wrap">
        <input
          type="search"
          className="form-input agent-slot-search"
          placeholder={
            activeService
              ? `Rechercher une action ${formatServiceLabel(activeService.name, locale)}...`
              : 'Rechercher une app, AI Agent, SQL, GitHub...'
          }
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          autoFocus
        />
      </div>

      <div className="agent-slot-drawer-body">
        {activeTriggerService && onSelectTrigger ? (
          <div className="agent-slot-list">
            {activeTriggerService.actions
              .filter(
                (a) =>
                  !q ||
                  a.name.toLowerCase().includes(q) ||
                  a.description.toLowerCase().includes(q),
              )
              .map((a) => (
                <button
                  key={a.name}
                  type="button"
                  className="agent-n8n-row"
                  onClick={() => {
                    onSelectTrigger(activeTriggerService.name, a.name);
                    onClose();
                  }}
                >
                  <span className="agent-n8n-avatar">
                    <BrandLogo service={activeTriggerService.name} size={19} />
                  </span>
                  <span className="agent-slot-item-text">
                    <strong>{a.name}</strong>
                    <small>{a.description}</small>
                  </span>
                </button>
              ))}
          </div>
        ) : activeService ? (
          <div className="agent-slot-list">
            {activeService.reactions
              .filter(
                (r) =>
                  !q ||
                  r.name.toLowerCase().includes(q) ||
                  r.description.toLowerCase().includes(q),
              )
              .map((r) => (
                <button
                  key={r.name}
                  type="button"
                  className="agent-n8n-row"
                  onClick={() => {
                    onSelectAction(activeService.name, r.name, r.defaultConfig);
                    onClose();
                  }}
                >
                  <span className="agent-n8n-avatar">
                    <BrandLogo service={activeService.name} size={19} />
                  </span>
                  <span className="agent-slot-item-text">
                    <strong>{r.name}</strong>
                    <small>{r.description}</small>
                  </span>
                </button>
              ))}
          </div>
        ) : (
          <div className="agent-slot-list">
            {showAiAgent && (
              <>
                <span className="agent-slot-group-label">{locale === 'en' ? 'AI' : 'IA'}</span>
                <button
                  type="button"
                  className="agent-n8n-row"
                  onClick={() => {
                    onSelectAction('ai', 'agent', { prompt: '{{ trigger.title }}' });
                    onClose();
                  }}
                >
                  <span className="agent-n8n-avatar">
                    <BrandLogo service="ai" size={20} />
                  </span>
                  <span className="agent-slot-item-text">
                    <strong>AI Agent</strong>
                    <small>Agent autonome avec Modèle, Mémoire Redis, Tools et JSON Output</small>
                  </span>
                </button>
              </>
            )}

            {showCondition && onSelectCondition && (
              <>
                <span className="agent-slot-group-label" style={{ marginTop: 8 }}>
                  {locale === 'en' ? 'Flow' : 'Logique / Flow'}
                </span>
                <button
                  type="button"
                  className="agent-n8n-row"
                  onClick={() => {
                    onSelectCondition();
                    onClose();
                  }}
                >
                  <span className="agent-n8n-avatar" style={{ fontWeight: 700, fontSize: 12, color: '#38bdf8' }}>
                    IF
                  </span>
                  <span className="agent-slot-item-text">
                    <strong>IF / ELSE Condition</strong>
                    <small>Route le workflow sur deux branches (TRUE / FALSE)</small>
                  </span>
                </button>
              </>
            )}

            {q && matchingFlatActions.length > 0 && (
              <>
                <span className="agent-slot-group-label" style={{ marginTop: 8 }}>
                  Actions correspondantes ({matchingFlatActions.length})
                </span>
                {matchingFlatActions.map((item) => (
                  <button
                    key={`${item.service}-${item.reaction}`}
                    type="button"
                    className="agent-n8n-row"
                    onClick={() => {
                      onSelectAction(item.service, item.reaction, item.defaultConfig);
                      onClose();
                    }}
                  >
                    <span className="agent-n8n-avatar">
                      <BrandLogo service={item.service} size={18} />
                    </span>
                    <span className="agent-slot-item-text">
                      <strong>
                        {item.serviceLabel} · {item.reaction}
                      </strong>
                      <small>{item.description}</small>
                    </span>
                  </button>
                ))}
              </>
            )}

            {onSelectTrigger && filteredTriggerServices.length > 0 && (
              <>
                <span className="agent-slot-group-label" style={{ marginTop: 8 }}>
                  {locale === 'en'
                    ? `Triggers (${filteredTriggerServices.length})`
                    : `Déclencheurs (${filteredTriggerServices.length})`}
                </span>
                {filteredTriggerServices.map((srv) => (
                  <button
                    key={`trig-${srv.name}`}
                    type="button"
                    className="agent-n8n-row"
                    onClick={() => {
                      if (srv.actions.length === 1) {
                        onSelectTrigger(srv.name, srv.actions[0].name);
                        onClose();
                      } else {
                        setPickedTriggerServiceName(srv.name);
                        setSearch('');
                      }
                    }}
                  >
                    <span className="agent-n8n-avatar">
                      <BrandLogo service={srv.name} size={19} />
                    </span>
                    <span className="agent-slot-item-text">
                      <strong>{formatServiceLabel(srv.name, locale)}</strong>
                      <small>
                        {srv.actions.length === 1
                          ? srv.actions[0].description
                          : `${srv.actions.length} déclencheurs`}
                      </small>
                    </span>
                    {srv.actions.length > 1 && <span className="agent-n8n-chevron">›</span>}
                  </button>
                ))}
              </>
            )}

            <span className="agent-slot-group-label" style={{ marginTop: 8 }}>
              Action in an app ({appServices.length})
            </span>
            {appServices.map((srv) => (
              <button
                key={srv.name}
                type="button"
                className="agent-n8n-row"
                onClick={() => {
                  if (srv.reactions.length === 1) {
                    const only = srv.reactions[0];
                    onSelectAction(srv.name, only.name, only.defaultConfig);
                    onClose();
                  } else {
                    setPickedServiceName(srv.name);
                    setSearch('');
                  }
                }}
              >
                <span className="agent-n8n-avatar">
                  <BrandLogo service={srv.name} size={19} />
                </span>
                <span className="agent-slot-item-text">
                  <strong>{formatServiceLabel(srv.name, locale)}</strong>
                  <small>
                    {srv.reactions.length === 1
                      ? srv.reactions[0].description
                      : `${srv.reactions.length} actions disponibles`}
                  </small>
                </span>
                {srv.reactions.length > 1 && <span className="agent-n8n-chevron">›</span>}
              </button>
            ))}
          </div>
        )}
      </div>
    </aside>
  );
}
