import { useState } from 'react';
import { ArrowRightIcon, PlusIcon, ServiceGlyph } from '../../components/ui/Icons';
import { StatusBadge } from '../../components/ui/StatusBadge';
import {
  collectWorkflowReactions,
  formatServiceLabel,
  resolveServiceIcon,
} from '../../data/seedData';
import {
  fetchWorkflowLogsRequest,
  getApiBaseUrl,
  getWorkflowHookRequest,
  pollWorkflowHookNowRequest,
  preflightWorkflowRequest,
  rotateWebhookSecretRequest,
  updateWorkflowHookRequest,
} from '../../lib/api/client';
import type {
  ExecutionLogResponse,
  HookResponse,
  HookTriggerType,
  PreflightReport,
  WebhookSecretRotateResponse,
  WorkflowResponse,
} from '../../types/api';

interface RoutinesViewProps {
  workflows: WorkflowResponse[];
  onToggleWorkflow: (workflow: WorkflowResponse) => void;
  onSimulateWorkflow: (workflow: WorkflowResponse) => Promise<void> | void;
  onExecuteWorkflow: (workflow: WorkflowResponse) => Promise<void>;
  onEditWorkflow: (workflow: WorkflowResponse) => void;
  onDeleteWorkflow: (workflowId: string) => void;
  onOpenBuilder: () => void;
}

const LOG_PAGE_SIZE = 5;

export function RoutinesView({
  workflows,
  onToggleWorkflow,
  onSimulateWorkflow,
  onExecuteWorkflow,
  onEditWorkflow,
  onDeleteWorkflow,
  onOpenBuilder,
}: RoutinesViewProps) {
  const [filter, setFilter] = useState<'all' | 'active' | 'paused'>('all');
  const [expandedId, setExpandedId] = useState<string | null>(null);
  const [panelTab, setPanelTab] = useState<'logs' | 'hook'>('logs');
  const [routineLogs, setRoutineLogs] = useState<ExecutionLogResponse[]>([]);
  const [hasMoreLogs, setHasMoreLogs] = useState(false);
  const [loadingPanel, setLoadingPanel] = useState(false);
  const [preflight, setPreflight] = useState<PreflightReport | null>(null);
  const [hookInfo, setHookInfo] = useState<HookResponse | null>(null);
  const [pollIntervalInput, setPollIntervalInput] = useState('60');
  const [rotatedSecret, setRotatedSecret] = useState<WebhookSecretRotateResponse | null>(null);
  const [hookNotice, setHookNotice] = useState<string | null>(null);
  const [hookError, setHookError] = useState<string | null>(null);
  const [busyAction, setBusyAction] = useState<string | null>(null);

  const activeCount = workflows.filter((wf) => wf.enabled).length;
  const filtered = workflows.filter((wf) => {
    if (filter === 'active') return wf.enabled;
    if (filter === 'paused') return !wf.enabled;
    return true;
  });

  async function loadLogsFor(wf: WorkflowResponse, beforeId?: number) {
    setLoadingPanel(true);
    try {
      const batch = await fetchWorkflowLogsRequest(wf, LOG_PAGE_SIZE, beforeId);
      setRoutineLogs((prev) => (beforeId ? [...prev, ...batch] : batch));
      setHasMoreLogs(batch.length === LOG_PAGE_SIZE);
    } finally {
      setLoadingPanel(false);
    }
  }

  async function loadHookFor(wf: WorkflowResponse) {
    setHookError(null);
    try {
      const hook = await getWorkflowHookRequest(wf.id);
      setHookInfo(hook);
      setPollIntervalInput(String(hook.poll_interval_sec));
    } catch (err) {
      setHookInfo(null);
      setHookError(err instanceof Error ? err.message : 'Hook indisponible.');
    }
  }

  async function toggleDetails(wf: WorkflowResponse) {
    if (expandedId === wf.id) {
      setExpandedId(null);
      setPreflight(null);
      setHookInfo(null);
      setRotatedSecret(null);
      return;
    }
    setExpandedId(wf.id);
    setPanelTab('logs');
    setPreflight(null);
    setHookInfo(null);
    setRotatedSecret(null);
    setHookNotice(null);
    setHookError(null);
    setRoutineLogs([]);
    await Promise.all([loadLogsFor(wf), loadHookFor(wf)]);
  }

  async function handleRunNow(wf: WorkflowResponse) {
    setBusyAction('execute');
    try {
      await onExecuteWorkflow(wf);
      await loadLogsFor(wf);
    } finally {
      setBusyAction(null);
    }
  }

  async function handleDryRun(wf: WorkflowResponse) {
    setBusyAction('dry-run');
    try {
      await onSimulateWorkflow(wf);
    } finally {
      setBusyAction(null);
    }
  }

  async function handlePreflight(wf: WorkflowResponse) {
    setBusyAction('preflight');
    try {
      const report = await preflightWorkflowRequest(wf.id, false);
      setPreflight(report);
    } finally {
      setBusyAction(null);
    }
  }

  async function handleUpdateHook(wf: WorkflowResponse, nextType?: HookTriggerType) {
    if (!hookInfo) return;
    setBusyAction('hook-save');
    setHookNotice(null);
    setHookError(null);
    try {
      const parsedInterval = Number.parseInt(pollIntervalInput, 10);
      const updated = await updateWorkflowHookRequest(wf.id, {
        trigger_type: nextType ?? hookInfo.trigger_type,
        poll_interval_sec: Number.isFinite(parsedInterval)
          ? Math.min(86_400, Math.max(10, parsedInterval))
          : hookInfo.poll_interval_sec,
      });
      setHookInfo(updated);
      setPollIntervalInput(String(updated.poll_interval_sec));
      setHookNotice('Configuration du déclencheur mise à jour.');
    } catch (err) {
      setHookError(err instanceof Error ? err.message : 'Échec de mise à jour du hook.');
    } finally {
      setBusyAction(null);
    }
  }

  async function handlePollNow(wf: WorkflowResponse) {
    setBusyAction('hook-poll');
    setHookNotice(null);
    setHookError(null);
    try {
      const res = await pollWorkflowHookNowRequest(wf.id);
      await Promise.all([loadHookFor(wf), loadLogsFor(wf)]);
      if (res.status === 'skipped_inactive') {
        setHookNotice('Sondage ignoré : active la routine avant de lancer un cycle.');
      } else {
        setHookNotice(
          `Cycle terminé (${res.status}) · ${res.events_fetched} lu(s), ${res.events_dispatched} déclenché(s), ${res.events_deduplicated} dédupliqué(s).`,
        );
      }
    } catch (err) {
      setHookError(err instanceof Error ? err.message : 'Échec du sondage manuel.');
    } finally {
      setBusyAction(null);
    }
  }

  async function handleRotateSecret(wf: WorkflowResponse) {
    setBusyAction('hook-secret');
    setHookNotice(null);
    setHookError(null);
    try {
      const rotated = await rotateWebhookSecretRequest(wf.id);
      setRotatedSecret(rotated);
      await loadHookFor(wf);
      setHookNotice('Nouveau secret HMAC-SHA256 généré (affiché une seule fois).');
    } catch (err) {
      setHookError(err instanceof Error ? err.message : 'Impossible de générer le secret webhook.');
    } finally {
      setBusyAction(null);
    }
  }

  async function copyText(value: string, label: string) {
    try {
      await navigator.clipboard.writeText(value);
      setHookNotice(`${label} copié dans le presse-papiers.`);
    } catch {
      setHookNotice(value);
    }
  }

  return (
    <section aria-label="Toutes les routines">
      <div className="toolbar-row">
        <div className="filter-pills" role="group" aria-label="Filtrer par état">
          <button
            type="button"
            className={`filter-pill ${filter === 'all' ? 'is-active' : ''}`}
            onClick={() => setFilter('all')}
          >
            Toutes ({workflows.length})
          </button>
          <button
            type="button"
            className={`filter-pill ${filter === 'active' ? 'is-active' : ''}`}
            onClick={() => setFilter('active')}
          >
            Actives ({activeCount})
          </button>
          <button
            type="button"
            className={`filter-pill ${filter === 'paused' ? 'is-active' : ''}`}
            onClick={() => setFilter('paused')}
          >
            En pause ({workflows.length - activeCount})
          </button>
        </div>

        <button type="button" className="primary-btn" onClick={onOpenBuilder}>
          <PlusIcon />
          <span>Nouvelle routine</span>
        </button>
      </div>

      <div className="routines-stack">
        {filtered.map((wf) => {
          const isOpen = expandedId === wf.id;
          const lastLogId = routineLogs[routineLogs.length - 1]?.id;
          const fullWebhookUrl = hookInfo?.webhook_url
            ? hookInfo.webhook_url.startsWith('http')
              ? hookInfo.webhook_url
              : `${getApiBaseUrl() || window.location.origin}${hookInfo.webhook_url}`
            : null;

          return (
            <div key={wf.id}>
              <article className="routine-card">
                <div className="routine-card-left">
                  <div className="icon-badge">
                    <ServiceGlyph name={resolveServiceIcon(wf.trigger.service)} />
                  </div>
                  <div className="routine-body">
                    <div className="routine-title-row">
                      <h3 className="routine-title">{wf.name}</h3>
                      {wf.condition && <span className="condition-chip">IF</span>}
                    </div>
                    <div className="routine-chain">
                      <span>
                        {formatServiceLabel(wf.trigger.service)} ({wf.trigger.action})
                      </span>
                      <span className="chain-arrow">
                        <ArrowRightIcon />
                      </span>
                      <span>
                        {collectWorkflowReactions(wf)
                          .map((r) => `${formatServiceLabel(r.service)} (${r.reaction})`)
                          .join(' → ')}
                      </span>
                    </div>
                  </div>
                </div>

                <div className="routine-controls">
                  <button
                    type="button"
                    className="ghost-btn"
                    onClick={() => onEditWorkflow(wf)}
                  >
                    Modifier
                  </button>
                  <button
                    type="button"
                    className="ghost-btn"
                    aria-expanded={isOpen}
                    onClick={() => void toggleDetails(wf)}
                  >
                    {isOpen ? 'Fermer' : 'Activité'}
                  </button>
                  <button
                    type="button"
                    className="ghost-btn"
                    aria-label={`Supprimer ${wf.name}`}
                    onClick={() => onDeleteWorkflow(wf.id)}
                  >
                    Supprimer
                  </button>
                  <button
                    type="button"
                    role="switch"
                    aria-checked={wf.enabled}
                    aria-label={`Activer ${wf.name}`}
                    className={`switch-btn ${wf.enabled ? 'is-on' : ''}`}
                    onClick={() => onToggleWorkflow(wf)}
                  >
                    <span className="switch-track">
                      <span className="switch-thumb" />
                    </span>
                  </button>
                </div>
              </article>

              {isOpen && (
                <div className="detail-panel" role="region" aria-label={`Détails ${wf.name}`}>
                  <div
                    style={{
                      display: 'flex',
                      flexWrap: 'wrap',
                      alignItems: 'center',
                      justifyContent: 'space-between',
                      gap: 10,
                      marginBottom: 14,
                    }}
                  >
                    <div className="filter-pills" role="tablist" aria-label="Section détail">
                      <button
                        type="button"
                        role="tab"
                        aria-selected={panelTab === 'logs'}
                        className={`filter-pill ${panelTab === 'logs' ? 'is-active' : ''}`}
                        onClick={() => setPanelTab('logs')}
                      >
                        Journaux
                      </button>
                      <button
                        type="button"
                        role="tab"
                        aria-selected={panelTab === 'hook'}
                        className={`filter-pill ${panelTab === 'hook' ? 'is-active' : ''}`}
                        onClick={() => setPanelTab('hook')}
                      >
                        Hook ({hookInfo?.trigger_type ?? 'poll'})
                      </button>
                    </div>

                    {panelTab === 'logs' && (
                      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
                        <button
                          type="button"
                          className="secondary-btn"
                          style={{ minHeight: 36, padding: '6px 12px' }}
                          disabled={busyAction !== null}
                          onClick={() => void handleRunNow(wf)}
                        >
                          {busyAction === 'execute' ? 'Exécution...' : 'Exécuter'}
                        </button>
                        <button
                          type="button"
                          className="ghost-btn"
                          style={{ minHeight: 36, padding: '6px 12px' }}
                          disabled={busyAction !== null}
                          onClick={() => void handleDryRun(wf)}
                        >
                          {busyAction === 'dry-run' ? 'Simulation...' : 'Dry-run'}
                        </button>
                        <button
                          type="button"
                          className="ghost-btn"
                          style={{ minHeight: 36, padding: '6px 12px' }}
                          disabled={busyAction !== null}
                          onClick={() => void handlePreflight(wf)}
                        >
                          Diagnostic
                        </button>
                      </div>
                    )}
                  </div>

                  {panelTab === 'logs' ? (
                    <>
                      {preflight && (
                        <div
                          className={preflight.ok ? 'notice-banner' : 'error-summary'}
                          style={{ marginBottom: 12 }}
                        >
                          {preflight.ok
                            ? 'Diagnostic pré-vol valide (structure, paramètres stricts et interpolations).'
                            : preflight.blocking_errors.map((e) => e.message).join(' · ')}
                        </div>
                      )}

                      {routineLogs.length === 0 && !loadingPanel ? (
                        <p className="form-hint">Aucune exécution enregistrée pour cette routine.</p>
                      ) : (
                        <div className="meanwhile-list">
                          {routineLogs.map((entry) => (
                            <div key={entry.id} className="meanwhile-item">
                              <div className="notif-item-row">
                                <StatusBadge status={entry.status} />
                                <span className="notif-item-time">
                                  {entry.duration_ms !== null ? `${entry.duration_ms} ms · ` : ''}
                                  {entry.executed_at}
                                </span>
                              </div>
                              <p className="meanwhile-event">
                                {entry.summary ?? entry.error_message ?? wf.name}
                              </p>
                              {entry.step_results.length > 0 && (
                                <div className="token-row">
                                  {entry.step_results.map((step, idx) => (
                                    <span key={`${entry.id}-${idx}`} className="meta-chip">
                                      {String(step.service ?? step.node_type ?? `étape ${idx + 1}`)}{' '}
                                      · {String(step.status ?? 'ok')}
                                    </span>
                                  ))}
                                </div>
                              )}
                            </div>
                          ))}
                        </div>
                      )}

                      {hasMoreLogs && lastLogId !== undefined && (
                        <div style={{ marginTop: 12 }}>
                          <button
                            type="button"
                            className="inline-link"
                            disabled={loadingPanel}
                            onClick={() => void loadLogsFor(wf, lastLogId)}
                          >
                            {loadingPanel
                              ? 'Chargement...'
                              : 'Afficher les exécutions plus anciennes'}
                          </button>
                        </div>
                      )}
                    </>
                  ) : (
                    <div style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
                      {hookNotice && (
                        <div className="notice-banner" role="status">
                          <span>{hookNotice}</span>
                        </div>
                      )}
                      {hookError && (
                        <div className="error-summary" role="alert" style={{ marginBottom: 0 }}>
                          {hookError}
                        </div>
                      )}

                      {hookInfo && (
                        <>
                          <div className="token-row" style={{ marginTop: 0 }}>
                            <span className="meta-chip">Mode : {hookInfo.trigger_type}</span>
                            <span className="meta-chip">
                              Intervalle : {hookInfo.poll_interval_sec}s
                            </span>
                            {hookInfo.last_polled_at && (
                              <span className="meta-chip">
                                Dernier poll :{' '}
                                {new Date(hookInfo.last_polled_at).toLocaleTimeString('fr-FR')}
                              </span>
                            )}
                            {hookInfo.consecutive_errors > 0 && (
                              <span className="meta-chip">
                                Erreurs : {hookInfo.consecutive_errors}
                              </span>
                            )}
                          </div>

                          <div
                            style={{
                              display: 'flex',
                              flexWrap: 'wrap',
                              alignItems: 'flex-end',
                              gap: 10,
                            }}
                          >
                            {hookInfo.supported_trigger_types.length > 1 && (
                              <div className="form-group" style={{ marginBottom: 0 }}>
                                <label className="form-label" htmlFor={`hk-mode-${wf.id}`}>
                                  Mode
                                </label>
                                <select
                                  id={`hk-mode-${wf.id}`}
                                  className="form-select"
                                  style={{ minHeight: 36, padding: '6px 10px' }}
                                  value={hookInfo.trigger_type}
                                  disabled={busyAction !== null}
                                  onChange={(e) =>
                                    void handleUpdateHook(wf, e.target.value as HookTriggerType)
                                  }
                                >
                                  {hookInfo.supported_trigger_types.map((t) => (
                                    <option key={t} value={t}>
                                      {t === 'webhook' ? 'Webhook HMAC' : 'Polling périodique'}
                                    </option>
                                  ))}
                                </select>
                              </div>
                            )}

                            {hookInfo.trigger_type === 'poll' && (
                              <>
                                <div className="form-group" style={{ marginBottom: 0 }}>
                                  <label className="form-label" htmlFor={`hk-int-${wf.id}`}>
                                    Intervalle (s)
                                  </label>
                                  <input
                                    id={`hk-int-${wf.id}`}
                                    type="number"
                                    min={10}
                                    max={86400}
                                    className="form-input"
                                    style={{ width: 110, minHeight: 36, padding: '6px 10px' }}
                                    value={pollIntervalInput}
                                    onChange={(e) => setPollIntervalInput(e.target.value)}
                                  />
                                </div>

                                <button
                                  type="button"
                                  className="ghost-btn"
                                  style={{ minHeight: 36, padding: '6px 12px' }}
                                  disabled={busyAction !== null}
                                  onClick={() => void handleUpdateHook(wf)}
                                >
                                  Appliquer
                                </button>

                                <button
                                  type="button"
                                  className="secondary-btn"
                                  style={{ minHeight: 36, padding: '6px 12px' }}
                                  disabled={busyAction !== null}
                                  onClick={() => void handlePollNow(wf)}
                                >
                                  {busyAction === 'hook-poll'
                                    ? 'Sondage...'
                                    : 'Sonder maintenant'}
                                </button>
                              </>
                            )}
                          </div>

                          {hookInfo.supported_trigger_types.includes('webhook') && (
                            <div
                              style={{
                                display: 'flex',
                                flexWrap: 'wrap',
                                alignItems: 'center',
                                gap: 8,
                              }}
                            >
                              {fullWebhookUrl && (
                                <button
                                  type="button"
                                  className="ghost-btn"
                                  style={{ minHeight: 36, padding: '6px 12px' }}
                                  onClick={() => void copyText(fullWebhookUrl, 'URL Webhook')}
                                >
                                  Copier URL Webhook
                                </button>
                              )}

                              <button
                                type="button"
                                className="secondary-btn"
                                style={{ minHeight: 36, padding: '6px 12px' }}
                                disabled={busyAction !== null}
                                onClick={() => void handleRotateSecret(wf)}
                              >
                                {hookInfo.has_webhook_secret
                                  ? 'Rotation secret HMAC'
                                  : 'Générer secret HMAC'}
                              </button>

                              {rotatedSecret && (
                                <button
                                  type="button"
                                  className="ghost-btn"
                                  style={{ minHeight: 36, padding: '6px 12px' }}
                                  onClick={() =>
                                    void copyText(rotatedSecret.webhook_secret, 'Secret HMAC')
                                  }
                                >
                                  Copier {rotatedSecret.webhook_secret.slice(0, 14)}…
                                </button>
                              )}
                            </div>
                          )}
                        </>
                      )}
                    </div>
                  )}
                </div>
              )}
            </div>
          );
        })}
      </div>
    </section>
  );
}
