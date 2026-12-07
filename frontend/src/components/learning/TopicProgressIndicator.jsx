import { CheckCircle2, Circle, CircleDot, Clock3, LockKeyhole } from 'lucide-react'

const progressStates = {
  LOCKED: { label: 'Locked', Icon: LockKeyhole },
  AVAILABLE: { label: 'Available', Icon: Circle },
  IN_PROGRESS: { label: 'In progress', Icon: CircleDot },
  ASSESSMENT_PENDING: { label: 'Assessment pending', Icon: Clock3 },
  RETRY_REQUIRED: { label: 'Retry required', Icon: Clock3 },
  COMPLETED: { label: 'Completed', Icon: CheckCircle2 },
}

export default function TopicProgressIndicator({ status = 'AVAILABLE', compact = false }) {
  const progress = progressStates[status] || progressStates.AVAILABLE
  const Icon = progress.Icon

  return (
    <span
      className={`topic-progress-indicator topic-progress-${status.toLowerCase()} ${compact ? 'compact' : ''}`}
      aria-label={`Topic status: ${progress.label}`}
      title={progress.label}
    >
      <Icon size={compact ? 13 : 15} aria-hidden="true" />
      {!compact && <span>{progress.label}</span>}
    </span>
  )
}
