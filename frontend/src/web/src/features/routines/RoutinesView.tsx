import { useState, type KeyboardEvent } from 'react';
import { ArrowRightIcon, PlusIcon, ServiceGlyph } from '../../components/ui/Icons';
import { StatusBadge } from '../../components/ui/StatusBadge';
import {
  collectWorkflowReactions,
  formatServiceLabel,
  resolveServiceIcon,
} from '../../data/seedData';
import { useI18n } from '../../i18n';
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
  const { dict, locale, fmt } = useI18n();
  const [filter, setFilter] = useState<'all' | 'active' | 'paused'>('all');
  const [expandedId, setExpandedId] = useState<string | null>(null);
  const [confirmDeleteId, setConfirmDeleteId] = useState<string | null>(null);
  const [panelTab, setPanelTab] = useState<'logs' | 'hook'>('logs');
  const [routineLogs, setRoutineLogs] = useState<ExecutionLogResponse[]>([]);
  const [hasMoreLogs, setHasMoreLogs] = useState(false);
  const [loadingPanel, setLoadingPanel] = useState(false);
  const [preflight, setPreflight] = useState<PreflightReport | null>(null);
  const [dryRunNotice, setDryRunNotice] = useState<string | null>(null);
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
      setHookError(err instanceof Error ? err.message : dict.routines.hook.unavailable);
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
    setDryRunNotice(null);
    try {
      await onSimulateWorkflow(wf);
      setDryRunNotice(fmt(dict.common.workflowDryRunDone, { name: wf.name }));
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
      setHookNotice(dict.routines.hook.updatedNotice);
    } catch (err) {
      setHookError(err instanceof Error ? err.message : dict.routines.hook.updateFailed);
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
        setHookNotice(dict.routines.hook.pollSkippedInactive);
      } else {
        setHookNotice(
          fmt(dict.routines.hook.pollSummary, {
            status: res.status,
            fetched: res.events_fetched,
            dispatched: res.events_dispatched,
            dedup: res.events_deduplicated,
          }),
        );
      }
    } catch (err) {
      setHookError(err instanceof Error ? err.message : dict.routines.hook.pollFailed);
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
      setHookNotice(dict.routines.hook.secretRotatedNotice);
    } catch (err) {
      setHookError(
        err instanceof Error ? err.message : dict.routines.hook.secretRotateFailed,
      );
    } finally {
      setBusyAction(null);
    }
  }

  async function copyText(value: string, label: string) {
    try {
      await navigator.clipboard.writeText(value);
      setHookNotice(fmt(dict.routines.hook.copiedNotice, { label }));
    } catch {
      setHookNotice(value);
    }
  }

  const timeLocale = locale === 'en' ? 'en-US' : 'fr-FR';

  return (
    <section aria-label={dict.routines.sectionAria}>
      <div className="toolbar-row">
        <div className="filter-pills" role="group" aria-label={dict.routines.filterAria}>
          <button
            type="button"
            className={`filter-pill ${filter === 'all' ? 'is-active' : ''}`}
            onClick={() => setFilter('all')}
          >
            {fmt(dict.routines.filters.all, { count: workflows.length })}
          </button>
          <button
            type="button"
            className={`filter-pill ${filter === 'active' ? 'is-active' : ''}`}
            onClick={() => setFilter('active')}
          >
            {fmt(dict.routines.filters.active, { count: activeCount })}
          </button>
          <button
            type="button"
            className={`filter-pill ${filter === 'paused' ? 'is-active' : ''}`}
            onClick={() => setFilter('paused')}
          >
            {fmt(dict.routines.filters.paused, { count: workflows.length - activeCount })}
          </button>
        </div>

        <button type="button" className="primary-btn" onClick={onOpenBuilder}>
          <PlusIcon />
          <span>{dict.routines.newRoutineBtn}</span>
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
                      {wf.condition && (
                        <span className="condition-chip">{dict.routines.ifChip}</span>
                      )}
                    </div>
                    <div className="routine-chain">
                      <span>
                        {formatServiceLabel(wf.trigger.service, locale)} ({wf.trigger.action})
                      </span>
                      <span className="chain-arrow">
                        <ArrowRightIcon />
                      </span>
                      <span>
                        {collectWorkflowReactions(wf)
                          .map(
                            (r) =>
                              `${formatServiceLabel(r.service, locale)} (${r.reaction})`,
                          )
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
                    {dict.common.edit}
                  </button>
                  <button
                    type="button"
                    className="ghost-btn"
                    aria-expanded={isOpen}
                    onClick={() => void toggleDetails(wf)}
                  >
                    {isOpen ? dict.common.close : dict.routines.activityBtn}
                  </button>
                  {confirmDeleteId === wf.id ? (
                    <>
                      <button
                        type="button"
                        className="danger-btn"
                        aria-label={fmt(dict.routines.confirmDeleteAria, { name: wf.name })}
                        onClick={() => {
                          setConfirmDeleteId(null);
                          onDeleteWorkflow(wf.id);
                        }}
                      >
                        {dict.common.confirm}
                      </button>
                      <button
                        type="button"
                        className="ghost-btn"
                        aria-label={fmt(dict.routines.cancelDeleteAria, { name: wf.name })}
                        onClick={() => setConfirmDeleteId(null)}
                      >
                        {dict.common.cancel}
                      </button>
                    </>
                  ) : (
                    <button
                      type="button"
                      className="ghost-btn"
                      aria-label={fmt(dict.routines.deleteAria, { name: wf.name })}
                      onClick={() => setConfirmDeleteId(wf.id)}
                    >
                      {dict.common.delete}
                    </button>
                  )}
                  <button
                    type="button"
                    role="switch"
                    aria-checked={wf.enabled}
                    aria-label={fmt(dict.routines.toggleAria, { name: wf.name })}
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
                <div
                  className="detail-panel"
                  role="region"
                  aria-label={fmt(dict.routines.detailsAria, { name: wf.name })}
                >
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
                    <div
                      className="filter-pills"
                      role="tablist"
                      aria-label={dict.routines.detailTabAria}
                      onKeyDown={(e: KeyboardEvent<HTMLDivElement>) => {
                        if (
                          e.key !== 'ArrowLeft' &&
                          e.key !== 'ArrowRight' &&
                          e.key !== 'Home' &&
                          e.key !== 'End'
                        ) {
                          return;
                        }
                        e.preventDefault();
                        const next: 'logs' | 'hook' =
                          e.key === 'Home'
                            ? 'logs'
                            : e.key === 'End'
                              ? 'hook'
                              : panelTab === 'logs'
                                ? 'hook'
                                : 'logs';
                        setPanelTab(next);
                        const tabId = next === 'logs' ? `tab-logs-${wf.id}` : `tab-hook-${wf.id}`;
                        requestAnimationFrame(() => document.getElementById(tabId)?.focus());
                      }}
                    >
                      <button
                        id={`tab-logs-${wf.id}`}
                        type="button"
                        role="tab"
                        tabIndex={panelTab === 'logs' ? 0 : -1}
                        aria-selected={panelTab === 'logs'}
                        aria-controls={`panel-${wf.id}`}
                        className={`filter-pill ${panelTab === 'logs' ? 'is-active' : ''}`}
                        onClick={() => setPanelTab('logs')}
                      >
                        {dict.routines.tabs.logs}
                      </button>
                      <button
                        id={`tab-hook-${wf.id}`}
                        type="button"
                        role="tab"
                        tabIndex={panelTab === 'hook' ? 0 : -1}
                        aria-selected={panelTab === 'hook'}
                        aria-controls={`panel-${wf.id}`}
                        className={`filter-pill ${panelTab === 'hook' ? 'is-active' : ''}`}
                        onClick={() => setPanelTab('hook')}
                      >
                        {fmt(dict.routines.tabs.hook, {
                          mode: hookInfo?.trigger_type ?? 'poll',
                        })}
                      </button>
                    </div>

                    {panelTab === 'logs' && (
                      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8 }}>
                        <button
                          type="button"
                          className="secondary-btn"
                          disabled={busyAction !== null}
                          onClick={() => void handleRunNow(wf)}
                        >
                          {busyAction === 'execute'
                            ? dict.routines.actions.executing
                            : dict.routines.actions.execute}
                        </button>
                        <button
                          type="button"
                          className="ghost-btn"
                          disabled={busyAction !== null}
                          onClick={() => void handleDryRun(wf)}
                        >
                          {busyAction === 'dry-run'
                            ? dict.routines.actions.simulating
                            : dict.routines.actions.dryRun}
                        </button>
                        <button
                          type="button"
                          className="ghost-btn"
                          disabled={busyAction !== null}
                          onClick={() => void handlePreflight(wf)}
                        >
                          {dict.routines.actions.preflight}
                        </button>
                      </div>
                    )}
                  </div>

                  <div
                    id={`panel-${wf.id}`}
                    role="tabpanel"
                    aria-labelledby={panelTab === 'logs' ? `tab-logs-${wf.id}` : `tab-hook-${wf.id}`}
                  >
                  {panelTab === 'logs' ? (
                    <>
                      {dryRunNotice && (
                        <div className="notice-banner" role="status" style={{ marginBottom: 12 }}>
                          {dryRunNotice}
                        </div>
                      )}
                      {preflight && (
                        <div
                          className={preflight.ok ? 'notice-banner' : 'error-summary'}
                          style={{ marginBottom: 12 }}
                        >
                          {preflight.ok
                            ? dict.routines.preflightOk
                            : preflight.blocking_errors.map((e) => e.message).join(' · ')}
                        </div>
                      )}

                      {routineLogs.length === 0 && !loadingPanel ? (
                        <p className="form-hint">{dict.routines.emptyLogs}</p>
                      ) : (
                        <div className="meanwhile-list">
                          {routineLogs.map((entry) => (
                            <div key={entry.id} className="meanwhile-item">
                              <div className="notif-item-row">
                                <StatusBadge status={entry.status} />
                                <span className="notif-item-time">
                                  {entry.duration_ms !== null
                                    ? fmt(dict.routines.durationPrefix, { ms: entry.duration_ms })
                                    : ''}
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
                                      {String(
                                        step.service ??
                                          step.node_type ??
                                          fmt(dict.routines.stepFallback, { index: idx + 1 }),
                                      )}{' '}
                                      ·{' '}
                                      {String(
                                        step.status ?? dict.routines.stepStatusFallback,
                                      )}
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
                              ? dict.routines.loading
                              : dict.routines.loadOlder}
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
                            <span className="meta-chip">
                              {fmt(dict.routines.hook.modeChip, { mode: hookInfo.trigger_type })}
                            </span>
                            <span className="meta-chip">
                              {fmt(dict.routines.hook.intervalChip, {
                                sec: hookInfo.poll_interval_sec,
                              })}
                            </span>
                            {hookInfo.last_polled_at && (
                              <span className="meta-chip">
                                {fmt(dict.routines.hook.lastPollChip, {
                                  time: new Date(hookInfo.last_polled_at).toLocaleTimeString(
                                    timeLocale,
                                  ),
                                })}
                              </span>
                            )}
                            {hookInfo.consecutive_errors > 0 && (
                              <span className="meta-chip">
                                {fmt(dict.routines.hook.errorsChip, {
                                  count: hookInfo.consecutive_errors,
                                })}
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
                                  {dict.routines.hook.modeLabel}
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
                                      {t === 'webhook'
                                        ? dict.routines.hook.webhookMode
                                        : dict.routines.hook.pollingMode}
                                    </option>
                                  ))}
                                </select>
                              </div>
                            )}

                            {hookInfo.trigger_type === 'poll' && (
                              <>
                                <div className="form-group" style={{ marginBottom: 0 }}>
                                  <label className="form-label" htmlFor={`hk-int-${wf.id}`}>
                                    {dict.routines.hook.intervalLabel}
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
                                  {dict.routines.hook.applyBtn}
                                </button>

                                <button
                                  type="button"
                                  className="secondary-btn"
                                  style={{ minHeight: 36, padding: '6px 12px' }}
                                  disabled={busyAction !== null}
                                  onClick={() => void handlePollNow(wf)}
                                >
                                  {busyAction === 'hook-poll'
                                    ? dict.routines.hook.pollingNowBtn
                                    : dict.routines.hook.pollNowBtn}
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
                                  onClick={() =>
                                    void copyText(
                                      fullWebhookUrl,
                                      dict.routines.hook.webhookUrlLabel,
                                    )
                                  }
                                >
                                  {dict.routines.hook.copyWebhookUrlBtn}
                                </button>
                              )}

                              <button
                                type="button"
                                className="secondary-btn"
                                disabled={busyAction !== null}
                                onClick={() => void handleRotateSecret(wf)}
                              >
                                {hookInfo.has_webhook_secret
                                  ? dict.routines.hook.rotateSecretBtn
                                  : dict.routines.hook.generateSecretBtn}
                              </button>

                              {rotatedSecret && (
                                <button
                                  type="button"
                                  className="ghost-btn"
                                  onClick={() =>
                                    void copyText(
                                      rotatedSecret.webhook_secret,
                                      dict.routines.hook.secretLabel,
                                    )
                                  }
                                >
                                  {fmt(dict.routines.hook.copySecretBtn, {
                                    preview: rotatedSecret.webhook_secret.slice(0, 14),
                                  })}
                                </button>
                              )}
                            </div>
                          )}
                        </>
                      )}
                    </div>
                  )}
                  </div>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </section>
  );
}
