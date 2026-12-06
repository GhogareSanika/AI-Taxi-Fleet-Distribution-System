const STYLES = {
  HIGH: 'bg-red-50 text-red-700 border-red-200',
  MEDIUM: 'bg-amber-50 text-amber-700 border-amber-200',
  LOW: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  AVAILABLE: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  BUSY: 'bg-amber-50 text-amber-700 border-amber-200',
  OFFLINE: 'bg-slate-100 text-slate-600 border-slate-200',
  PENDING_DRIVER: 'bg-blue-50 text-blue-700 border-blue-200',
  ACCEPTED: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  REJECTED: 'bg-red-50 text-red-700 border-red-200',
  ADMIN_REJECTED: 'bg-slate-100 text-slate-600 border-slate-200',
  Completed: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  'In Progress': 'bg-blue-50 text-blue-700 border-blue-200',
  Assigned: 'bg-indigo-50 text-indigo-700 border-indigo-200',
  'Cancelled by Driver': 'bg-red-50 text-red-700 border-red-200',
  'Cancelled by Customer': 'bg-rose-50 text-rose-700 border-rose-200',
  'No Driver Found': 'bg-orange-50 text-orange-700 border-orange-200',
  Incomplete: 'bg-amber-50 text-amber-700 border-amber-200',
  SIMULATED_PUNE: 'bg-indigo-50 text-indigo-700 border-indigo-200',
  SIMULATED_PUNE_SCENARIO: 'bg-indigo-50 text-indigo-700 border-indigo-200',
  HISTORICAL_NCR: 'bg-slate-100 text-slate-700 border-slate-300',
  HISTORICAL_NCR_MODEL: 'bg-slate-100 text-slate-700 border-slate-300',
}

export function StatusBadge({ value, label }) {
  const style = STYLES[value] || 'bg-slate-100 text-slate-700 border-slate-200'
  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border ${style}`}
    >
      {label || value}
    </span>
  )
}
