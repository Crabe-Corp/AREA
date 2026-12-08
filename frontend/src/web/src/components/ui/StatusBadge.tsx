import { useI18n } from '../../i18n';
import type { ExecutionStatus } from '../../types/api';
import { StatusIcon } from './Icons';

const STATUS_TONE: Record<ExecutionStatus, 'success' | 'error' | 'running'> = {
  success: 'success',
  failed: 'error',
  running: 'running',
  pending: 'running',
  skipped: 'success',
  deferred: 'running',
};

export function StatusBadge({ status }: { status: ExecutionStatus }) {
  const { dict } = useI18n();
  const tone = STATUS_TONE[status];

  return (
    <span className={`status-badge is-${tone}`}>
      <StatusIcon kind={tone} />
      <span>{dict.status[status]}</span>
    </span>
  );
}
