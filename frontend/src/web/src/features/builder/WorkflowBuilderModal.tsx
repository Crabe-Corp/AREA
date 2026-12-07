import { useEffect, useMemo, useRef, useState, type FormEvent } from 'react';
import { formatServiceLabel } from '../../data/seedData';
import type {
  ConditionOperator,
  ReactionSpec,
  ServiceItem,
  WorkflowCreateRequest,
} from '../../types/api';
import { PlusIcon } from '../../components/ui/Icons';

interface WorkflowBuilderModalProps {
  catalog: ServiceItem[];
  onClose: () => void;
  onCreate: (payload: WorkflowCreateRequest) => Promise<void>;
}

interface DraftReaction {
  id: string;
  service: string;
  reaction: string;
  target: string;
  template: string;
}

const OPERATORS: { value: ConditionOperator; label: string }[] = [
  { value: 'eq', label: 'égal à (eq)' },
  { value: 'neq', label: 'différent de (neq)' },
  { value: 'contains', label: 'contient (contains)' },
  { value: 'gt', label: 'supérieur à (gt)' },
  { value: 'lt', label: 'inférieur à (lt)' },
  { value: 'exists', label: 'existe (exists)' },
];

export function WorkflowBuilderModal({
  catalog,
  onClose,
  onCreate,
}: WorkflowBuilderModalProps) {
  const triggerServices = useMemo(
    () => catalog.filter((s) => s.actions.length > 0),
    [catalog],
  );
  const reactionServices = useMemo(
    () => catalog.filter((s) => s.reactions.length > 0),
    [catalog],
  );

  const firstTriggerService = triggerServices[0]?.name ?? 'github';
  const firstTriggerAction = triggerServices[0]?.actions[0]?.name ?? 'pull_request_opened';
  const firstReactionService = reactionServices[0]?.name ?? 'discord';
  const firstReactionName = reactionServices[0]?.reactions[0]?.name ?? 'send_message';

  const [name, setName] = useState('');
  const [description, setDescription] = useState('');
  const [triggerService, setTriggerService] = useState(firstTriggerService);
  const [triggerAction, setTriggerAction] = useState(firstTriggerAction);
  const [triggerTarget, setTriggerTarget] = useState('Crabe-Corp/AREA');

  const [useCondition, setUseCondition] = useState(false);
  const [conditionField, setConditionField] = useState('trigger.title');
  const [conditionOperator, setConditionOperator] = useState<ConditionOperator>('contains');
  const [conditionValue, setConditionValue] = useState('feat');

  const [reactions, setReactions] = useState<DraftReaction[]>([
    {
      id: 'react-1',
      service: firstReactionService,
      reaction: firstReactionName,
      target: '#automatisations',
      template: 'Événement détecté : {{ trigger.title }}',
    },
  ]);

  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const errorRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    function onKeyDown(e: KeyboardEvent) {
      if (e.key === 'Escape') onClose();
    }
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [onClose]);

  const currentTriggerService = triggerServices.find((s) => s.name === triggerService);
  const currentTriggerAction = currentTriggerService?.actions.find(
    (a) => a.name === triggerAction,
  );
  const availableFields = currentTriggerAction?.outputFields ?? ['title', 'author', 'url'];

  function handleTriggerServiceChange(nextService: string) {
    setTriggerService(nextService);
    const srv = triggerServices.find((s) => s.name === nextService);
    const firstAct = srv?.actions[0];
    if (firstAct) {
      setTriggerAction(firstAct.name);
      if (firstAct.outputFields?.[0]) {
        setConditionField(`trigger.${firstAct.outputFields[0]}`);
      }
    }
  }

  function addReactionNode() {
    setReactions((prev) => [
      ...prev,
      {
        id: `react-${Date.now()}`,
        service: firstReactionService,
        reaction: firstReactionName,
        target: '#ops',
        template: 'Suivi automatique : {{ trigger.url }}',
      },
    ]);
  }

  function updateReaction(id: string, patch: Partial<DraftReaction>) {
    setReactions((prev) =>
      prev.map((item) => {
        if (item.id !== id) return item;
        const updated = { ...item, ...patch };
        if (patch.service) {
          const srv = reactionServices.find((s) => s.name === patch.service);
          if (srv?.reactions[0]) {
            updated.reaction = srv.reactions[0].name;
          }
        }
        return updated;
      }),
    );
  }

  function removeReaction(id: string) {
    if (reactions.length <= 1) return;
    setReactions((prev) => prev.filter((item) => item.id !== id));
  }

  function insertToken(reactionId: string, field: string) {
    const token = `{{ trigger.${field} }}`;
    setReactions((prev) =>
      prev.map((item) =>
        item.id === reactionId
          ? { ...item, template: `${item.template} ${token}`.trim() }
          : item,
      ),
    );
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setErrorMsg(null);

    const cleanName = name.trim();
    if (!cleanName) {
      setErrorMsg('Indique un nom explicite pour cette routine AREA.');
      requestAnimationFrame(() => errorRef.current?.focus());
      return;
    }

    const builtReactions: ReactionSpec[] = reactions.map((r) => ({
      service: r.service,
      reaction: r.reaction,
      config: {
        target: r.target.trim(),
        content: r.template.trim(),
      },
    }));

    const payload: WorkflowCreateRequest = {
      name: cleanName,
      description:
        description.trim() ||
        `Automatisation ${formatServiceLabel(triggerService)} vers ${builtReactions
          .map((r) => formatServiceLabel(r.service))
          .join(', ')}`,
      enabled: true,
      trigger: {
        service: triggerService,
        action: triggerAction,
        config: { source: triggerTarget.trim() },
      },
      condition: useCondition
        ? {
            field: conditionField.trim(),
            operator: conditionOperator,
            value: conditionOperator === 'exists' ? null : conditionValue.trim(),
          }
        : null,
      reactions: builtReactions,
    };

    setSubmitting(true);
    try {
      await onCreate(payload);
      onClose();
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Impossible de créer la routine.');
      requestAnimationFrame(() => errorRef.current?.focus());
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div
      className="modal-backdrop"
      role="dialog"
      aria-modal="true"
      aria-labelledby="builder-modal-title"
    >
      <div className="modal-card">
        <div className="modal-header">
          <div>
            <span className="builder-step-tag">Constructeur AREA · MVP-18</span>
            <h2 id="builder-modal-title" className="modal-title">
              Composer une routine Action → Réactions
            </h2>
          </div>
          <button
            type="button"
            className="icon-btn"
            aria-label="Fermer le constructeur"
            onClick={onClose}
          >
            Fermer
          </button>
        </div>

        {errorMsg && (
          <div ref={errorRef} tabIndex={-1} role="alert" className="error-summary">
            {errorMsg}
          </div>
        )}

        <form onSubmit={handleSubmit} noValidate>
          <div className="form-grid">
            <div className="form-group">
              <label className="form-label" htmlFor="wf-name">
                Nom de la routine
              </label>
              <input
                id="wf-name"
                className="form-input"
                placeholder="Ex. Alerte PR critique sur Discord"
                value={name}
                onChange={(e) => setName(e.target.value)}
                required
              />
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="wf-desc">
                Objectif (optionnel)
              </label>
              <input
                id="wf-desc"
                className="form-input"
                placeholder="Résumé lisible dans le tableau de bord"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
              />
            </div>
          </div>

          <div className="builder-node">
            <div className="builder-node-header">
              <span className="builder-step-tag">01 · Déclencheur (Trigger)</span>
            </div>
            <div className="form-grid">
              <div className="form-group" style={{ marginBottom: 0 }}>
                <label className="form-label" htmlFor="wf-trigger-service">
                  Service source
                </label>
                <select
                  id="wf-trigger-service"
                  className="form-select"
                  value={triggerService}
                  onChange={(e) => handleTriggerServiceChange(e.target.value)}
                >
                  {triggerServices.map((srv) => (
                    <option key={srv.name} value={srv.name}>
                      {srv.displayName ?? formatServiceLabel(srv.name)}
                    </option>
                  ))}
                </select>
              </div>

              <div className="form-group" style={{ marginBottom: 0 }}>
                <label className="form-label" htmlFor="wf-trigger-action">
                  Événement écouté
                </label>
                <select
                  id="wf-trigger-action"
                  className="form-select"
                  value={triggerAction}
                  onChange={(e) => setTriggerAction(e.target.value)}
                >
                  {currentTriggerService?.actions.map((act) => (
                    <option key={act.name} value={act.name}>
                      {act.description} ({act.name})
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div className="form-group" style={{ marginTop: 12, marginBottom: 0 }}>
              <label className="form-label" htmlFor="wf-trigger-target">
                Cible / filtre source (dépôt, salon, requête)
              </label>
              <input
                id="wf-trigger-target"
                className="form-input"
                value={triggerTarget}
                onChange={(e) => setTriggerTarget(e.target.value)}
              />
            </div>
          </div>

          <div className="builder-node">
            <div className="builder-node-header">
              <span className="builder-step-tag">02 · Condition IF / ELSE (optionnelle)</span>
              <button
                type="button"
                className="ghost-btn"
                aria-pressed={useCondition}
                onClick={() => setUseCondition((v) => !v)}
              >
                {useCondition ? 'Retirer la condition' : 'Ajouter un filtre IF'}
              </button>
            </div>

            {useCondition ? (
              <div className="form-grid">
                <div className="form-group" style={{ marginBottom: 0 }}>
                  <label className="form-label" htmlFor="wf-cond-field">
                    Champ inspecté
                  </label>
                  <select
                    id="wf-cond-field"
                    className="form-select"
                    value={conditionField}
                    onChange={(e) => setConditionField(e.target.value)}
                  >
                    {availableFields.map((field) => (
                      <option key={field} value={`trigger.${field}`}>
                        trigger.{field}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="form-group" style={{ marginBottom: 0 }}>
                  <label className="form-label" htmlFor="wf-cond-op">
                    Opérateur
                  </label>
                  <select
                    id="wf-cond-op"
                    className="form-select"
                    value={conditionOperator}
                    onChange={(e) => setConditionOperator(e.target.value as ConditionOperator)}
                  >
                    {OPERATORS.map((op) => (
                      <option key={op.value} value={op.value}>
                        {op.label}
                      </option>
                    ))}
                  </select>
                </div>

                {conditionOperator !== 'exists' && (
                  <div className="form-group" style={{ marginBottom: 0 }}>
                    <label className="form-label" htmlFor="wf-cond-val">
                      Valeur attendue
                    </label>
                    <input
                      id="wf-cond-val"
                      className="form-input"
                      value={conditionValue}
                      onChange={(e) => setConditionValue(e.target.value)}
                    />
                  </div>
                )}
              </div>
            ) : (
              <p className="form-hint">
                Sans filtre, la routine exécute ses réactions à chaque déclenchement.
              </p>
            )}
          </div>

          {reactions.map((item, idx) => {
            const srv = reactionServices.find((s) => s.name === item.service);
            return (
              <div key={item.id} className="builder-node">
                <div className="builder-node-header">
                  <span className="builder-step-tag">
                    03.{idx + 1} · Réaction #{idx + 1}
                  </span>
                  {reactions.length > 1 && (
                    <button
                      type="button"
                      className="ghost-btn"
                      onClick={() => removeReaction(item.id)}
                    >
                      Supprimer
                    </button>
                  )}
                </div>

                <div className="form-grid">
                  <div className="form-group" style={{ marginBottom: 0 }}>
                    <label className="form-label" htmlFor={`react-srv-${item.id}`}>
                      Service cible
                    </label>
                    <select
                      id={`react-srv-${item.id}`}
                      className="form-select"
                      value={item.service}
                      onChange={(e) => updateReaction(item.id, { service: e.target.value })}
                    >
                      {reactionServices.map((s) => (
                        <option key={s.name} value={s.name}>
                          {s.displayName ?? formatServiceLabel(s.name)}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div className="form-group" style={{ marginBottom: 0 }}>
                    <label className="form-label" htmlFor={`react-act-${item.id}`}>
                      Action exécutée
                    </label>
                    <select
                      id={`react-act-${item.id}`}
                      className="form-select"
                      value={item.reaction}
                      onChange={(e) => updateReaction(item.id, { reaction: e.target.value })}
                    >
                      {srv?.reactions.map((r) => (
                        <option key={r.name} value={r.name}>
                          {r.description} ({r.name})
                        </option>
                      ))}
                    </select>
                  </div>
                </div>

                <div className="form-group" style={{ marginTop: 12 }}>
                  <label className="form-label" htmlFor={`react-target-${item.id}`}>
                    Destination (salon, base Notion, destinataire, job)
                  </label>
                  <input
                    id={`react-target-${item.id}`}
                    className="form-input"
                    value={item.target}
                    onChange={(e) => updateReaction(item.id, { target: e.target.value })}
                  />
                </div>

                <div className="form-group" style={{ marginBottom: 0 }}>
                  <label className="form-label" htmlFor={`react-tpl-${item.id}`}>
                    Contenu interpolé (sans eval, variables sûres)
                  </label>
                  <textarea
                    id={`react-tpl-${item.id}`}
                    className="form-textarea"
                    value={item.template}
                    onChange={(e) => updateReaction(item.id, { template: e.target.value })}
                  />
                  <p className="form-hint">
                    Insérer une donnée du déclencheur :
                  </p>
                  <div className="token-row">
                    {availableFields.map((field) => (
                      <button
                        key={field}
                        type="button"
                        className="token-chip"
                        onClick={() => insertToken(item.id, field)}
                      >
                        {`+ {{ trigger.${field} }}`}
                      </button>
                    ))}
                  </div>
                </div>
              </div>
            );
          })}

          <button type="button" className="secondary-btn" onClick={addReactionNode}>
            <PlusIcon />
            <span>Ajouter une réaction en chaîne</span>
          </button>

          <div className="modal-actions">
            <button type="button" className="ghost-btn" onClick={onClose}>
              Annuler
            </button>
            <button type="submit" className="primary-btn" disabled={submitting}>
              {submitting ? 'Validation en cours...' : 'Activer la routine AREA'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
