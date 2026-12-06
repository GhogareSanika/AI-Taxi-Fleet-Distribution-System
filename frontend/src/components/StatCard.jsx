export function StatCard({ title, value, subtitle, icon: Icon, accent = 'navy' }) {
  const accents = {
    navy: 'bg-navy-50 text-navy-800',
    emerald: 'bg-emerald-50 text-emerald-700',
    amber: 'bg-amber-50 text-amber-700',
    red: 'bg-red-50 text-red-700',
    blue: 'bg-blue-50 text-blue-700',
    slate: 'bg-slate-100 text-slate-700',
  }

  return (
    <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm flex items-start justify-between gap-4">
      <div>
        <p className="text-xs font-semibold uppercase tracking-wider text-slate-500">{title}</p>
        <p className="mt-2 text-2xl font-bold text-slate-900 tabular-nums">{value}</p>
        {subtitle && <p className="mt-1 text-xs text-slate-500">{subtitle}</p>}
      </div>
      {Icon && (
        <div className={`p-2.5 rounded-lg shrink-0 ${accents[accent] || accents.navy}`}>
          <Icon className="w-5 h-5" />
        </div>
      )}
    </div>
  )
}
