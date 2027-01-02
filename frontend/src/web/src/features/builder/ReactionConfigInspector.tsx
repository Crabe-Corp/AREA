import { useState } from 'react';
import { BrandLogo } from '../../components/ui/BrandLogo';
import { formatServiceLabel } from '../../data/seedData';
import { useI18n } from '../../i18n';
import type { WorkflowResponse } from '../../types/api';

interface ReactionConfigInspectorProps {
  service: string;
  reaction: string;
  config: Record<string, unknown>;
  availableTokens: string[];
  workflows: WorkflowResponse[];
  currentWorkflowId?: string | null;
  onChange: (nextConfig: Record<string, unknown>) => void;
  onSwitchAction: () => void;
}

function strVal(cfg: Record<string, unknown>, key: string, fallback = ''): string {
  const v = cfg[key];
  if (v === undefined || v === null) return fallback;
  return typeof v === 'string' ? v : String(v);
}

function TokenBar({
  tokens,
  onInsert,
}: {
  tokens: string[];
  onInsert: (token: string) => void;
}) {
  if (tokens.length === 0) return null;
  return (
    <div className="token-row">
      {tokens.slice(0, 12).map((tok) => (
        <button
          key={tok}
          type="button"
          className="token-chip"
          onClick={() => onInsert(`{{ ${tok} }}`)}
        >
          {`+ {{ ${tok} }}`}
        </button>
      ))}
    </div>
  );
}

export function ReactionConfigInspector({
  service,
  reaction,
  config,
  availableTokens,
  workflows,
  currentWorkflowId,
  onChange,
  onSwitchAction,
}: ReactionConfigInspectorProps) {
  const { locale } = useI18n();
  const [jsonDraft, setJsonDraft] = useState<string>(() => {
    const raw = service === 'subworkflow' ? config.payload : config.parameters;
    if (raw && typeof raw === 'object') return JSON.stringify(raw, null, 2);
    return typeof raw === 'string' ? raw : '';
  });
  const [jsonErr, setJsonErr] = useState<string | null>(null);

  function setField(key: string, value: unknown) {
    const next = { ...config, [key]: value };
    if (value === '' || value === undefined) {
      delete next[key];
    }
    onChange(next);
  }

  function appendToken(key: string, token: string) {
    const current = strVal(config, key);
    setField(key, `${current} ${token}`.trim());
  }

  return (
    <div className="agent-inspector">
      <div className="agent-sub-header-card">
        <BrandLogo service={service} size={22} />
        <div style={{ flex: 1, minWidth: 0 }}>
          <strong style={{ display: 'block', fontSize: 13 }}>
            {formatServiceLabel(service, locale)}
          </strong>
          <small style={{ color: 'var(--color-secondary-text)', fontSize: 11 }}>{reaction}</small>
        </div>
        <button type="button" className="ghost-btn agent-add-tool-btn" onClick={onSwitchAction}>
          Changer
        </button>
      </div>

      {service === 'discord' && (
        <>
          <div className="studio-field-section">
            <label className="form-label" htmlFor="rc-dc-dest">
              Salon (Channel ID) ou Webhook URL
            </label>
            <input
              id="rc-dc-dest"
              type="text"
              className="form-input"
              placeholder="1581386244355788820 ou https://discord.com/api/webhooks/..."
              value={strVal(config, 'webhook_url') || strVal(config, 'channel_id')}
              onChange={(e) => {
                const raw = e.target.value.trim();
                const next = { ...config };
                if (raw.startsWith('https://')) {
                  delete next.channel_id;
                  next.webhook_url = raw;
                } else {
                  delete next.webhook_url;
                  if (raw) next.channel_id = raw;
                  else delete next.channel_id;
                }
                onChange(next);
              }}
            />
          </div>

          <div className="studio-field-section">
            <label className="form-label" htmlFor="rc-dc-content">
              Message
            </label>
            <textarea
              id="rc-dc-content"
              className="form-textarea"
              placeholder="Nouvel événement : {{ trigger.title }}"
              value={strVal(config, 'content')}
              onChange={(e) => setField('content', e.target.value)}
            />
            <TokenBar tokens={availableTokens} onInsert={(t) => appendToken('content', t)} />
          </div>

          <div className="studio-field-section">
            <label className="form-label" htmlFor="rc-dc-embed">
              Titre Embed (optionnel)
            </label>
            <input
              id="rc-dc-embed"
              type="text"
              className="form-input"
              placeholder="Alerte AREA"
              value={strVal(config, 'embed_title')}
              onChange={(e) => setField('embed_title', e.target.value)}
            />
          </div>
        </>
      )}

      {service === 'github' && (
        <>
          <div className="agent-inspector-grid">
            <div className="studio-field-section">
              <label className="form-label" htmlFor="rc-gh-owner">
                Owner / Org
              </label>
              <input
                id="rc-gh-owner"
                type="text"
                className="form-input"
                placeholder="Crabe-Corp"
                value={strVal(config, 'owner')}
                onChange={(e) => setField('owner', e.target.value)}
              />
            </div>
            <div className="studio-field-section">
              <label className="form-label" htmlFor="rc-gh-repo">
                Repository
              </label>
              <input
                id="rc-gh-repo"
                type="text"
                className="form-input"
                placeholder="AREA"
                value={strVal(config, 'repo')}
                onChange={(e) => setField('repo', e.target.value)}
              />
            </div>
          </div>

          {reaction === 'comment_pr_or_issue' ? (
            <>
              <div className="studio-field-section">
                <label className="form-label" htmlFor="rc-gh-num">
                  Numéro PR / Issue
                </label>
                <input
                  id="rc-gh-num"
                  type="text"
                  className="form-input"
                  placeholder="42 ou {{ trigger.number }}"
                  value={strVal(config, 'number')}
                  onChange={(e) => {
                    const v = e.target.value;
                    const parsed = Number.parseInt(v, 10);
                    setField('number', /^\d+$/.test(v.trim()) ? parsed : v);
                  }}
                />
              </div>
              <div className="studio-field-section">
                <label className="form-label" htmlFor="rc-gh-body">
                  Commentaire
                </label>
                <textarea
                  id="rc-gh-body"
                  className="form-textarea"
                  placeholder="Merci pour la PR {{ trigger.title }} !"
                  value={strVal(config, 'body')}
                  onChange={(e) => setField('body', e.target.value)}
                />
                <TokenBar tokens={availableTokens} onInsert={(t) => appendToken('body', t)} />
              </div>
            </>
          ) : (
            <>
              <div className="studio-field-section">
                <label className="form-label" htmlFor="rc-gh-title">
                  Titre de l&apos;Issue
                </label>
                <input
                  id="rc-gh-title"
                  type="text"
                  className="form-input"
                  placeholder="[Incident] {{ trigger.title }}"
                  value={strVal(config, 'title')}
                  onChange={(e) => setField('title', e.target.value)}
                />
                <TokenBar tokens={availableTokens} onInsert={(t) => appendToken('title', t)} />
              </div>
              <div className="studio-field-section">
                <label className="form-label" htmlFor="rc-gh-issue-body">
                  Description (optionnel)
                </label>
                <textarea
                  id="rc-gh-issue-body"
                  className="form-textarea"
                  placeholder="Détails de l'incident..."
                  value={strVal(config, 'body')}
                  onChange={(e) => setField('body', e.target.value)}
                />
                <TokenBar tokens={availableTokens} onInsert={(t) => appendToken('body', t)} />
              </div>
            </>
          )}
        </>
      )}

      {service === 'jenkins' && (
        <>
          <div className="studio-field-section">
            <label className="form-label" htmlFor="rc-jk-job">
              Job Name
            </label>
            <input
              id="rc-jk-job"
              type="text"
              className="form-input"
              placeholder="TEST/deploy_job"
              value={strVal(config, 'job_name')}
              onChange={(e) => setField('job_name', e.target.value)}
            />
          </div>

          {reaction !== 'trigger_job' && reaction !== 'list_jobs' && (
            <div className="studio-field-section">
              <label className="form-label" htmlFor="rc-jk-build">
                Build Number (ou lastBuild)
              </label>
              <input
                id="rc-jk-build"
                type="text"
                className="form-input"
                placeholder="lastBuild ou {{ trigger.build_number }}"
                value={strVal(config, 'build_number', 'lastBuild')}
                onChange={(e) => setField('build_number', e.target.value)}
              />
            </div>
          )}

          {reaction === 'trigger_job' && (
            <div className="studio-field-section">
              <label className="form-label" htmlFor="rc-jk-params">
                Build Parameters (JSON optionnel)
              </label>
              <textarea
                id="rc-jk-params"
                className="form-textarea"
                style={{ fontFamily: 'monospace', fontSize: 12, minHeight: 68 }}
                placeholder='{"BRANCH": "main"}'
                value={jsonDraft}
                onChange={(e) => {
                  const raw = e.target.value;
                  setJsonDraft(raw);
                  if (!raw.trim()) {
                    setJsonErr(null);
                    setField('parameters', undefined);
                    return;
                  }
                  try {
                    const parsed = JSON.parse(raw);
                    if (parsed && typeof parsed === 'object' && !Array.isArray(parsed)) {
                      setJsonErr(null);
                      setField('parameters', parsed);
                    } else {
                      setJsonErr('Doit être un objet JSON { ... }.');
                    }
                  } catch {
                    setJsonErr('JSON invalide.');
                  }
                }}
              />
              {jsonErr && (
                <p className="routine-trigger" style={{ fontSize: 11, color: '#f87171', marginTop: 4 }}>
                  {jsonErr}
                </p>
              )}
            </div>
          )}
        </>
      )}

      {service === 'database' && (
        <>
          <p className="agent-slot-callout">
            Exécution SQL en <strong>lecture seule</strong> (`SELECT`/`WITH` uniquement, transaction `READ ONLY`, anti-SSRF).
          </p>
          <div className="studio-field-section">
            <label className="form-label" htmlFor="rc-db-sql">
              Requête SQL (SELECT)
            </label>
            <textarea
              id="rc-db-sql"
              className="form-textarea"
              style={{ fontFamily: 'monospace', fontSize: 12, minHeight: 92 }}
              placeholder="SELECT id, status FROM builds ORDER BY id DESC LIMIT 20"
              value={strVal(config, 'query', 'SELECT 1 AS status LIMIT 10')}
              onChange={(e) => setField('query', e.target.value)}
            />
          </div>
          <div className="studio-field-section">
            <label className="form-label" htmlFor="rc-db-limit">
              Limite max de lignes (1–200)
            </label>
            <input
              id="rc-db-limit"
              type="number"
              min={1}
              max={200}
              className="form-input"
              value={Number(config.max_rows ?? 50)}
              onChange={(e) =>
                setField('max_rows', Math.max(1, Math.min(200, Number(e.target.value) || 50)))
              }
            />
          </div>
        </>
      )}

      {service === 'subworkflow' && (
        <>
          <div className="studio-field-section">
            <label className="form-label" htmlFor="rc-sub-wf">
              Workflow cible
            </label>
            <select
              id="rc-sub-wf"
              className="form-input"
              value={strVal(config, 'workflow_id')}
              onChange={(e) => setField('workflow_id', e.target.value)}
            >
              <option value="">— Choisir un workflow —</option>
              {workflows
                .filter((w) => w.id !== currentWorkflowId)
                .map((w) => (
                  <option key={w.id} value={w.id}>
                    {w.name} {w.enabled ? '' : '(désactivé)'}
                  </option>
                ))}
            </select>
          </div>
          <div className="studio-field-section">
            <label className="form-label" htmlFor="rc-sub-payload">
              Payload transmis (JSON)
            </label>
            <textarea
              id="rc-sub-payload"
              className="form-textarea"
              style={{ fontFamily: 'monospace', fontSize: 12, minHeight: 74 }}
              placeholder='{"source": "{{ trigger.title }}"}'
              value={jsonDraft}
              onChange={(e) => {
                const raw = e.target.value;
                setJsonDraft(raw);
                if (!raw.trim()) {
                  setJsonErr(null);
                  setField('payload', {});
                  return;
                }
                try {
                  const parsed = JSON.parse(raw);
                  setJsonErr(null);
                  setField('payload', parsed);
                } catch {
                  setJsonErr(null);
                  setField('payload', raw);
                }
              }}
            />
            <TokenBar
              tokens={availableTokens}
              onInsert={(t) => {
                const next = `${jsonDraft} ${t}`.trim();
                setJsonDraft(next);
                setField('payload', next);
              }}
            />
          </div>
        </>
      )}

      {service === 'notion' && (
        <>
          <div className="studio-field-section">
            <label className="form-label" htmlFor="rc-nt-db">
              Database ID Notion
            </label>
            <input
              id="rc-nt-db"
              type="text"
              className="form-input"
              placeholder="db_comptabilite_solar"
              value={strVal(config, 'database_id')}
              onChange={(e) => setField('database_id', e.target.value)}
            />
          </div>
          <div className="studio-field-section">
            <label className="form-label" htmlFor="rc-nt-title">
              Titre de l&apos;entrée
            </label>
            <input
              id="rc-nt-title"
              type="text"
              className="form-input"
              placeholder="{{ trigger.title }}"
              value={strVal(config, 'title')}
              onChange={(e) => setField('title', e.target.value)}
            />
            <TokenBar tokens={availableTokens} onInsert={(t) => appendToken('title', t)} />
          </div>
        </>
      )}

      {service === 'google' && (
        <>
          {reaction === 'create_event' ? (
            <>
              <div className="studio-field-section">
                <label className="form-label" htmlFor="rc-gg-sum">
                  Titre de l&apos;événement
                </label>
                <input
                  id="rc-gg-sum"
                  type="text"
                  className="form-input"
                  value={strVal(config, 'summary')}
                  onChange={(e) => setField('summary', e.target.value)}
                />
              </div>
              <div className="agent-inspector-grid">
                <div className="studio-field-section">
                  <label className="form-label" htmlFor="rc-gg-start">
                    Début (ISO)
                  </label>
                  <input
                    id="rc-gg-start"
                    type="text"
                    className="form-input"
                    value={strVal(config, 'start_time', '2027-01-03T09:00:00Z')}
                    onChange={(e) => setField('start_time', e.target.value)}
                  />
                </div>
                <div className="studio-field-section">
                  <label className="form-label" htmlFor="rc-gg-end">
                    Fin (ISO)
                  </label>
                  <input
                    id="rc-gg-end"
                    type="text"
                    className="form-input"
                    value={strVal(config, 'end_time', '2027-01-03T09:30:00Z')}
                    onChange={(e) => setField('end_time', e.target.value)}
                  />
                </div>
              </div>
            </>
          ) : (
            <>
              <div className="studio-field-section">
                <label className="form-label" htmlFor="rc-gg-to">
                  Destinataire (To)
                </label>
                <input
                  id="rc-gg-to"
                  type="email"
                  className="form-input"
                  placeholder="equipe@epitech.eu"
                  value={strVal(config, 'to')}
                  onChange={(e) => setField('to', e.target.value)}
                />
              </div>
              <div className="studio-field-section">
                <label className="form-label" htmlFor="rc-gg-subj">
                  Sujet
                </label>
                <input
                  id="rc-gg-subj"
                  type="text"
                  className="form-input"
                  value={strVal(config, 'subject')}
                  onChange={(e) => setField('subject', e.target.value)}
                />
              </div>
              <div className="studio-field-section">
                <label className="form-label" htmlFor="rc-gg-body">
                  Corps de l&apos;email
                </label>
                <textarea
                  id="rc-gg-body"
                  className="form-textarea"
                  value={strVal(config, 'body')}
                  onChange={(e) => setField('body', e.target.value)}
                />
                <TokenBar tokens={availableTokens} onInsert={(t) => appendToken('body', t)} />
              </div>
            </>
          )}
        </>
      )}

      {!['discord', 'github', 'jenkins', 'database', 'subworkflow', 'notion', 'google'].includes(service) && (
        <>
          <div className="studio-field-section">
            <label className="form-label" htmlFor="rc-gen-target">
              Cible
            </label>
            <input
              id="rc-gen-target"
              type="text"
              className="form-input"
              value={strVal(config, 'target')}
              onChange={(e) => setField('target', e.target.value)}
            />
          </div>
          <div className="studio-field-section">
            <label className="form-label" htmlFor="rc-gen-content">
              Contenu
            </label>
            <textarea
              id="rc-gen-content"
              className="form-textarea"
              value={strVal(config, 'content')}
              onChange={(e) => setField('content', e.target.value)}
            />
            <TokenBar tokens={availableTokens} onInsert={(t) => appendToken('content', t)} />
          </div>
        </>
      )}
    </div>
  );
}
