import { useState } from 'react';
import type { StepResultItem } from '../../types/api';

export type InspectorTab = 'parameters' | 'input' | 'output';

interface NodeIoTabsProps {
  activeTab: InspectorTab;
  onTabChange: (tab: InspectorTab) => void;
  hasInput: boolean;
  hasOutput: boolean;
  stepStatus?: string | null;
}

export function NodeIoTabs({
  activeTab,
  onTabChange,
  hasInput,
  hasOutput,
  stepStatus,
}: NodeIoTabsProps) {
  return (
    <div className="studio-io-tabs" role="tablist" aria-label="Node inspector tabs">
      <button
        type="button"
        role="tab"
        aria-selected={activeTab === 'parameters'}
        className={`studio-io-tab ${activeTab === 'parameters' ? 'is-active' : ''}`}
        onClick={() => onTabChange('parameters')}
      >
        Parameters
      </button>
      <button
        type="button"
        role="tab"
        aria-selected={activeTab === 'input'}
        className={`studio-io-tab ${activeTab === 'input' ? 'is-active' : ''}`}
        onClick={() => onTabChange('input')}
      >
        Input
        {hasInput && <span className="studio-io-dot" aria-hidden="true" />}
      </button>
      <button
        type="button"
        role="tab"
        aria-selected={activeTab === 'output'}
        className={`studio-io-tab ${activeTab === 'output' ? 'is-active' : ''}`}
        onClick={() => onTabChange('output')}
      >
        Output
        {hasOutput && (
          <span
            className={`studio-io-dot ${stepStatus === 'failed' ? 'is-error' : 'is-ok'}`}
            aria-hidden="true"
          />
        )}
      </button>
    </div>
  );
}

interface NodeIoViewerProps {
  mode: 'input' | 'output';
  data: unknown;
  stepResult?: StepResultItem | null;
  executing: boolean;
  canExecute: boolean;
  onExecute: () => void;
}

export function NodeIoViewer({
  mode,
  data,
  stepResult,
  executing,
  canExecute,
  onExecute,
}: NodeIoViewerProps) {
  const [copied, setCopied] = useState(false);

  const hasData =
    data !== null &&
    data !== undefined &&
    (typeof data !== 'object' || Object.keys(data as Record<string, unknown>).length > 0);

  const formatted = hasData ? JSON.stringify(data, null, 2) : '';

  function handleCopy() {
    if (!formatted) return;
    void navigator.clipboard?.writeText(formatted);
    setCopied(true);
    setTimeout(() => setCopied(false), 1500);
  }

  return (
    <div className="studio-io-panel">
      {mode === 'output' && stepResult && (
        <div className="studio-io-meta">
          <span
            className={`status-badge ${stepResult.status === 'failed' ? 'is-error' : 'is-success'}`}
          >
            {stepResult.status}
          </span>
          {typeof stepResult.duration_ms === 'number' && (
            <span className="studio-io-duration">{stepResult.duration_ms} ms</span>
          )}
          {stepResult.error_code && (
            <code className="studio-io-errcode">{stepResult.error_code}</code>
          )}
        </div>
      )}

      {mode === 'output' && stepResult?.error_message && (
        <div className="studio-io-error-box">{stepResult.error_message}</div>
      )}

      {hasData ? (
        <>
          <div className="studio-io-toolbar">
            <span className="form-label" style={{ margin: 0 }}>
              {mode === 'input' ? 'Données reçues (JSON)' : 'Sortie du nœud (JSON)'}
            </span>
            <button type="button" className="ghost-btn agent-add-tool-btn" onClick={handleCopy}>
              {copied ? 'Copié ✓' : 'Copier JSON'}
            </button>
          </div>
          <pre className="studio-io-json">{formatted}</pre>
        </>
      ) : (
        <div className="studio-io-empty">
          <p>
            {mode === 'input'
              ? 'Aucune donnée en entrée pour ce nœud.'
              : 'Aucune sortie enregistrée — exécute le workflow pour voir la sortie réelle.'}
          </p>
          <button
            type="button"
            className="primary-btn"
            disabled={executing || !canExecute}
            onClick={onExecute}
          >
            {executing ? 'Exécution…' : '▶ Exécuter le workflow'}
          </button>
          {!canExecute && (
            <small style={{ color: 'var(--color-secondary-text)', marginTop: 6 }}>
              Enregistre d&apos;abord le workflow pour l&apos;exécuter en réel.
            </small>
          )}
        </div>
      )}
    </div>
  );
}
