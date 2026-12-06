import { useCallback, useEffect, useState } from 'react'
import { Eye, Search, X } from 'lucide-react'
import { apiRequest } from '../services/api'
import { StatusBadge } from '../components/StatusBadge'

export function RidesPage() {
  const [data, setData] = useState({ items: [], total: 0, page: 1, total_pages: 1 })
  const [filterOptions, setFilterOptions] = useState({
    booking_statuses: [],
    pickup_locations: [],
  })
  const [loading, setLoading] = useState(true)
  const [selectedRide, setSelectedRide] = useState(null)

  const [filters, setFilters] = useState({
    data_source: 'SIMULATED_PUNE',
    q: '',
    date: '',
    pickup_location: '',
    booking_status: '',
    page: 1,
  })

  const loadRides = useCallback(async () => {
    setLoading(true)
    try {
      const qs = new URLSearchParams()
      qs.set('data_source', filters.data_source)
      qs.set('page', String(filters.page))
      qs.set('page_size', '15')
      if (filters.q) qs.set('q', filters.q)
      if (filters.date) qs.set('date', filters.date)
      if (filters.pickup_location) qs.set('pickup_location', filters.pickup_location)
      if (filters.booking_status) qs.set('booking_status', filters.booking_status)

      const [ridesRes, optsRes] = await Promise.all([
        apiRequest(`/api/rides?${qs.toString()}`),
        apiRequest(`/api/rides/filters?data_source=${filters.data_source}`),
      ])
      setData(ridesRes)
      setFilterOptions(optsRes)
    } finally {
      setLoading(false)
    }
  }, [filters])

  useEffect(() => {
    loadRides()
  }, [loadRides])

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Ride Management</h1>
        <p className="text-sm text-slate-500 mt-0.5">
          Simulated Pune demonstration rides kept explicitly separate from historical 2024 NCR records.
        </p>
      </div>

      {/* Filters */}
      <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-sm grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
        <div>
          <label className="block text-xs font-semibold text-slate-500 mb-1">Dataset Source</label>
          <select
            value={filters.data_source}
            onChange={(e) =>
              setFilters((f) => ({
                ...f,
                data_source: e.target.value,
                pickup_location: '',
                page: 1,
              }))
            }
            className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
          >
            <option value="SIMULATED_PUNE">Simulated Pune Pilot</option>
            <option value="HISTORICAL_NCR">Historical NCR (160,609)</option>
            <option value="ALL">All Records</option>
          </select>
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-500 mb-1">Search</label>
          <div className="relative">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
            <input
              value={filters.q}
              onChange={(e) => setFilters((f) => ({ ...f, q: e.target.value, page: 1 }))}
              placeholder="Booking ID, zone..."
              className="w-full pl-9 pr-3 py-2 text-sm border border-slate-300 rounded-lg"
            />
          </div>
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-500 mb-1">Date</label>
          <input
            type="date"
            value={filters.date}
            onChange={(e) => setFilters((f) => ({ ...f, date: e.target.value, page: 1 }))}
            className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
          />
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-500 mb-1">Pickup Zone</label>
          <select
            value={filters.pickup_location}
            onChange={(e) =>
              setFilters((f) => ({ ...f, pickup_location: e.target.value, page: 1 }))
            }
            className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
          >
            <option value="">All Locations</option>
            {filterOptions.pickup_locations.map((loc) => (
              <option key={loc} value={loc}>
                {loc}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-500 mb-1">Booking Status</label>
          <select
            value={filters.booking_status}
            onChange={(e) =>
              setFilters((f) => ({ ...f, booking_status: e.target.value, page: 1 }))
            }
            className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
          >
            <option value="">All Statuses</option>
            {filterOptions.booking_statuses.map((st) => (
              <option key={st} value={st}>
                {st}
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Table */}
      <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
        <div className="flex items-center justify-between mb-4 text-xs text-slate-500">
          <span>Showing {data.total.toLocaleString()} matching rides</span>
          <span>
            Page {data.page} of {data.total_pages}
          </span>
        </div>

        {loading ? (
          <p className="text-sm text-slate-500">Loading rides...</p>
        ) : data.items.length === 0 ? (
          <p className="text-sm text-slate-500">No rides matched the current filters.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="border-b border-slate-200 text-slate-500 uppercase">
                <tr>
                  <th className="py-2 pr-3">Booking ID</th>
                  <th className="py-2 pr-3">Source</th>
                  <th className="py-2 pr-3">Date &amp; Hour</th>
                  <th className="py-2 pr-3">Pickup → Drop</th>
                  <th className="py-2 pr-3">Vehicle</th>
                  <th className="py-2 pr-3">Fare (₹)</th>
                  <th className="py-2 pr-3">Status</th>
                  <th className="py-2">Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {data.items.map((r) => (
                  <tr key={r.id}>
                    <td className="py-2.5 pr-3 font-mono font-semibold text-slate-800">
                      {r.booking_id}
                    </td>
                    <td className="py-2.5 pr-3">
                      <StatusBadge value={r.data_source} />
                    </td>
                    <td className="py-2.5 pr-3 text-slate-600">
                      {r.ride_date} {String(r.ride_hour).padStart(2, '0')}:00
                    </td>
                    <td className="py-2.5 pr-3 text-slate-800">
                      <strong>{r.pickup_location_name}</strong> → {r.drop_location_name}
                    </td>
                    <td className="py-2.5 pr-3 text-slate-600">{r.vehicle_type}</td>
                    <td className="py-2.5 pr-3 tabular-nums">
                      {r.booking_value != null ? `₹${r.booking_value}` : '—'}
                    </td>
                    <td className="py-2.5 pr-3">
                      <StatusBadge value={r.booking_status} />
                    </td>
                    <td className="py-2.5">
                      <button
                        onClick={() => setSelectedRide(r)}
                        className="p-1.5 rounded border border-slate-200 hover:bg-slate-100 text-slate-700"
                      >
                        <Eye className="w-3.5 h-3.5" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        <div className="flex items-center justify-end gap-2 mt-4">
          <button
            disabled={filters.page <= 1}
            onClick={() => setFilters((f) => ({ ...f, page: f.page - 1 }))}
            className="px-3 py-1.5 text-xs font-semibold rounded border border-slate-300 disabled:opacity-40"
          >
            Previous
          </button>
          <button
            disabled={filters.page >= data.total_pages}
            onClick={() => setFilters((f) => ({ ...f, page: f.page + 1 }))}
            className="px-3 py-1.5 text-xs font-semibold rounded border border-slate-300 disabled:opacity-40"
          >
            Next
          </button>
        </div>
      </div>

      {/* Ride Detail Modal */}
      {selectedRide && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-xl max-w-md w-full p-6 shadow-xl text-xs space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="text-base font-bold text-slate-900">
                Ride Details — {selectedRide.booking_id}
              </h3>
              <button onClick={() => setSelectedRide(null)} className="text-slate-400">
                <X className="w-5 h-5" />
              </button>
            </div>
            <div className="grid grid-cols-2 gap-3 bg-slate-50 p-4 rounded-lg border border-slate-200">
              <div><span className="text-slate-400 block">Source</span><strong>{selectedRide.data_source}</strong></div>
              <div><span className="text-slate-400 block">Status</span><strong>{selectedRide.booking_status}</strong></div>
              <div><span className="text-slate-400 block">Pickup</span><strong>{selectedRide.pickup_location_name}</strong></div>
              <div><span className="text-slate-400 block">Drop</span><strong>{selectedRide.drop_location_name}</strong></div>
              <div><span className="text-slate-400 block">Vehicle</span><strong>{selectedRide.vehicle_type}</strong></div>
              <div><span className="text-slate-400 block">Event</span><strong>{selectedRide.event_name}</strong></div>
              <div><span className="text-slate-400 block">Distance</span><strong>{selectedRide.ride_distance ?? '—'} km</strong></div>
              <div><span className="text-slate-400 block">Value</span><strong>{selectedRide.booking_value ?? '—'}</strong></div>
              <div><span className="text-slate-400 block">Payment</span><strong>{selectedRide.payment_method ?? '—'}</strong></div>
              <div><span className="text-slate-400 block">Driver</span><strong>{selectedRide.driver_name || 'Historical / Unassigned'}</strong></div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
