import { useEffect, useState } from 'react'
import { Check, GitBranch, RefreshCw, X } from 'lucide-react'
import { apiRequest } from '../services/api'
import { StatusBadge } from '../components/StatusBadge'

export function AllocationsPage() {
  const [plan, setPlan] = useState(null)
  const [historyData, setHistoryData] = useState({ allocations: [], audit_history: [] })
  const [loading, setLoading] = useState(false)
  const [actionMsg, setActionMsg] = useState('')
  const [error, setError] = useState('')

  const [form, setForm] = useState({
    target_date: new Date().toISOString().slice(0, 10),
    target_hour: 18,
    event_type: 'Normal Day',
  })

  const loadHistory = async () => {
    try {
      const data = await apiRequest('/api/allocations/history?limit=40')
      setHistoryData(data)
    } catch (err) {
      setError(err.message || 'Failed to load allocation history')
    }
  }

  const generateRecommendations = async () => {
    setLoading(true)
    setError('')
    setActionMsg('')
    try {
      const res = await apiRequest('/api/allocations/recommend', {
        method: 'POST',
        body: JSON.stringify({
          target_date: form.target_date,
          target_hour: Number(form.target_hour),
          event_type: form.event_type,
        }),
      })
      setPlan(res)
    } catch (err) {
      setError(err.message || 'Failed to generate allocation recommendations')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    generateRecommendations()
    loadHistory()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const handleDecision = async (rec, type) => {
    setError('')
    setActionMsg('')
    try {
      const endpoint = type === 'approve' ? '/api/allocations/approve' : '/api/allocations/reject'
      const res = await apiRequest(endpoint, {
        method: 'POST',
        body: JSON.stringify({
          driver_id: rec.driver_id,
          zone_id: rec.target_zone_id,
          recommended_drivers_needed: rec.recommended_drivers_needed,
          distance_km: rec.distance_km,
          reason: rec.reason,
        }),
      })
      setActionMsg(res.message)
      await Promise.all([generateRecommendations(), loadHistory()])
    } catch (err) {
      setError(err.message || `Failed to ${type} recommendation`)
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Driver Allocation Engine</h1>
          <p className="text-sm text-slate-500 mt-0.5">
            Calculates zone driver requirements from RF demand forecasts and dispatches nearest available drivers without double-booking.
          </p>
        </div>
      </div>

      {/* Controls */}
      <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-sm grid grid-cols-1 sm:grid-cols-4 gap-3 items-end">
        <div>
          <label className="block text-xs font-semibold text-slate-500 mb-1">Target Date</label>
          <input
            type="date"
            value={form.target_date}
            onChange={(e) => setForm((f) => ({ ...f, target_date: e.target.value }))}
            className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
          />
        </div>
        <div>
          <label className="block text-xs font-semibold text-slate-500 mb-1">Time Hour</label>
          <select
            value={form.target_hour}
            onChange={(e) => setForm((f) => ({ ...f, target_hour: Number(e.target.value) }))}
            className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
          >
            {Array.from({ length: 24 }, (_, h) => (
              <option key={h} value={h}>
                {String(h).padStart(2, '0')}:00
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="block text-xs font-semibold text-slate-500 mb-1">Event Scenario</label>
          <select
            value={form.event_type}
            onChange={(e) => setForm((f) => ({ ...f, event_type: e.target.value }))}
            className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
          >
            <option value="Normal Day">Normal Day</option>
            <option value="Monsoon">Monsoon</option>
            <option value="Wedding_Season">Wedding_Season</option>
            <option value="Diwali">Diwali</option>
          </select>
        </div>
        <button
          onClick={generateRecommendations}
          disabled={loading}
          className="inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-lg bg-navy-900 hover:bg-navy-800 text-white text-sm font-semibold"
        >
          <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          Run Allocation Engine
        </button>
      </div>

      {actionMsg && (
        <div className="p-3.5 rounded-xl bg-emerald-50 border border-emerald-200 text-sm text-emerald-800">
          {actionMsg}
        </div>
      )}
      {error && (
        <div className="p-3.5 rounded-xl bg-red-50 border border-red-200 text-sm text-red-700">
          {error}
        </div>
      )}

      {/* Recommended Driver Moves */}
      <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-2">
            <GitBranch className="w-4 h-4 text-navy-800" />
            <h2 className="text-sm font-bold text-slate-900">
              Recommended Driver Reallocations ({plan?.recommendations?.length || 0})
            </h2>
          </div>
        </div>

        {!plan?.recommendations?.length ? (
          <p className="text-xs text-slate-500">
            No additional driver moves recommended right now (either all high-demand shortages are already assigned or no eligible available drivers remain unlocked).
          </p>
        ) : (
          <div className="space-y-3">
            {plan.recommendations.map((rec) => (
              <div
                key={`${rec.driver_id}-${rec.target_zone_id}`}
                className="p-4 rounded-xl border border-slate-200 bg-slate-50/70 flex flex-col lg:flex-row lg:items-center justify-between gap-4"
              >
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="text-sm font-bold text-slate-900">
                      {rec.driver_name} ({rec.driver_code})
                    </span>
                    <span className="text-xs text-slate-500">
                      {rec.from_zone_name} →{' '}
                      <strong className="text-navy-800">{rec.target_zone_name}</strong>
                    </span>
                    <StatusBadge value={rec.demand_level} />
                    <span className="text-xs font-medium text-slate-600">
                      • {rec.distance_km} km away
                    </span>
                  </div>
                  <p className="text-xs text-slate-600">{rec.reason}</p>
                </div>

                <div className="flex items-center gap-2 shrink-0">
                  <button
                    onClick={() => handleDecision(rec, 'approve')}
                    className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold"
                  >
                    <Check className="w-3.5 h-3.5" />
                    Approve Allocation
                  </button>
                  <button
                    onClick={() => handleDecision(rec, 'reject')}
                    className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-white hover:bg-slate-100 text-slate-700 border border-slate-300 text-xs font-semibold"
                  >
                    <X className="w-3.5 h-3.5" />
                    Reject
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Zone-wise Demand vs Supply Summary */}
      {plan?.zone_summaries && (
        <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
          <h2 className="text-sm font-bold text-slate-900 mb-4">Zone-Wise Demand &amp; Fleet Coverage</h2>
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="border-b border-slate-200 text-slate-500 uppercase">
                <tr>
                  <th className="py-2 pr-3">Zone</th>
                  <th className="py-2 pr-3">Predicted Demand</th>
                  <th className="py-2 pr-3">Level</th>
                  <th className="py-2 pr-3">Available</th>
                  <th className="py-2 pr-3">Assigned</th>
                  <th className="py-2 pr-3">Required</th>
                  <th className="py-2">Recommended Additional</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {plan.zone_summaries.map((z) => (
                  <tr key={z.zone_id}>
                    <td className="py-2.5 pr-3 font-semibold text-slate-900">{z.zone_name}</td>
                    <td className="py-2.5 pr-3 tabular-nums">{z.predicted_demand}</td>
                    <td className="py-2.5 pr-3">
                      <StatusBadge value={z.demand_level} />
                    </td>
                    <td className="py-2.5 pr-3 font-semibold text-emerald-700">
                      {z.available_drivers}
                    </td>
                    <td className="py-2.5 pr-3 font-semibold text-blue-700">
                      {z.assigned_drivers}
                    </td>
                    <td className="py-2.5 pr-3 font-semibold text-slate-900">
                      {z.required_drivers}
                    </td>
                    <td className="py-2.5 font-bold text-red-600">
                      {z.recommended_additional_drivers}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Allocation History & Audit Log */}
      <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
        <h2 className="text-sm font-bold text-slate-900 mb-4">Allocation Audit History</h2>
        {historyData.audit_history.length === 0 ? (
          <p className="text-xs text-slate-500">No allocation actions recorded yet.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="border-b border-slate-200 text-slate-500 uppercase">
                <tr>
                  <th className="py-2 pr-3">Allocation #</th>
                  <th className="py-2 pr-3">Driver</th>
                  <th className="py-2 pr-3">Target Zone</th>
                  <th className="py-2 pr-3">Action</th>
                  <th className="py-2 pr-3">Notes</th>
                  <th className="py-2">Timestamp</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {historyData.audit_history.map((h) => (
                  <tr key={h.id}>
                    <td className="py-2.5 pr-3 font-mono text-slate-600">#{h.allocation_id}</td>
                    <td className="py-2.5 pr-3 font-semibold text-slate-900">{h.driver}</td>
                    <td className="py-2.5 pr-3 text-slate-700">{h.zone}</td>
                    <td className="py-2.5 pr-3">
                      <StatusBadge value={h.action} />
                    </td>
                    <td className="py-2.5 pr-3 text-slate-600">{h.notes}</td>
                    <td className="py-2.5 text-slate-400">
                      {new Date(h.created_at).toLocaleString()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
