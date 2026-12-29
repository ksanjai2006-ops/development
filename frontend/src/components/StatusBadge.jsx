export default function StatusBadge({ status }) {
  const config = {
    completed: { dot: '#10b981', label: 'Completed' },
    processing: { dot: '#3b82f6', label: 'Processing' },
    queued: { dot: '#64748b', label: 'Queued' },
    failed: { dot: '#ef4444', label: 'Failed' },
  }
  const item = config[status] || config.queued

  return (
    <span className="status-pill">
      <span className="status-dot" style={{ backgroundColor: item.dot }} />
      <span>{item.label}</span>
    </span>
  )
}
