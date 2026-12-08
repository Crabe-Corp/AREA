import type { ExecutionStatus } from '../../types/api';
import { StatusIcon } from './Icons';

const STATUS_MAP: Record<
  ExecutionStatus,
  { label: string; tone: 'success' | 'error' | 'running' }
> = {
  success: { label: 'Réussi', tone: 'success' },
  failed: { label: 'Erreur', tone: 'error' },
  running: { label: 'En cours', tone: 'running' },
  pending: { label: 'En attente', tone: 'running' },
  skipped: { label: 'Ignoré (condition)', tone: 'success' },
  deferred: { label: 'Différé', tone: 'running' },
};

export function StatusBadge({ status }: { status: ExecutionStatus }) {
  const meta = STATUS_MAP[status];
  return (
    <span className={`status-badge is-${meta.tone}`}>
      <StatusIcon kind={meta.tone} />
      <span>{meta.label}</span>
    </span>
  );
}
