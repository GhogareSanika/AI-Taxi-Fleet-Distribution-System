import { useCallback, useEffect, useState } from 'react'
import {
  Bell,
  Car,
  Check,
  Flame,
  MapPin,
  Power,
  RefreshCw,
  Route,
  X,
} from 'lucide-react'
import { apiRequest } from '../services/api'
import { StatusBadge } from '../components/StatusBadge'

export function DriverDashboardPage() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [actionMsg, setActionMsg] = useState('')
  const [error, setError] = useState('')

  const loadDriverConsole = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const res = await apiRequest('/api/driver/me')
      setData(res)
    } catch (err) {
      setError(err.message || 'Failed to load driver dashboard')
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    loadDriverConsole()
  }, [loadDriverConsole])

  const toggleOnlineStatus = async (nextStatus) => {
    setError('')
    setActionMsg('')
    try {
      await apiRequest('/api/driver/status', {
        method: 'PATCH',
        body: JSON.stringify({ status: nextStatus }),
      })
      setActionMsg(`Driver status updated to ${nextStatus}.`)
      await loadDriverConsole()
    } catch (err) {
      setError(err.message || 'Could not update status')
    }
  }

  const respondAllocation = async (allocationId, decision) => {
    setError('')
    setActionMsg('')
    try {
      const res = await apiRequest(`/api/driver/allocations/${allocationId}/respond`, {
        method: 'POST',
        body: JSON.stringify({ decision }),
      })
      setActionMsg(res.message)
      await loadDriverConsole()
    } catch (err) {
      setError(err.message || 'Could not respond to allocation')
    }
  }

  const updateRideStatus = async (rideId, bookingStatus) => {
    setError('')
    setActionMsg('')
    try {
      await apiRequest(`/api/driver/rides/${rideId}/status`, {
        method: 'PATCH',
        body: JSON.stringify({ booking_status: bookingStatus }),
      })
      setActionMsg(`Ride updated to ${bookingStatus}.`)
      await loadDriverConsole()
    } catch (err) {
      setError(err.message || 'Failed to update ride')
    }
  }

  const markRead = async (notifId) => {
    await apiRequest(`/api/notifications/${notifId}/read`, { method: 'PATCH' })
    await loadDriverConsole()
  }

  if (loading && !data) {
    return <p className="text-sm text-slate-500">Loading driver console...</p>
  }

  const driver = data?.driver
  const activeAlloc = data?.active_allocation
  const topHotspot = data?.recommended_high_demand_zone

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Driver Operations Console</h1>
          <p className="text-sm text-slate-500 mt-0.5">
            Simulated Pune Pilot • Manage your availability, zone allocations, and active trips.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={() => toggleOnlineStatus('AVAILABLE')}
            disabled={driver?.status === 'AVAILABLE'}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold disabled:opacity-40"
          >
            <Power className="w-3.5 h-3.5" />
            Go Online
          </button>
          <button
            onClick={() => toggleOnlineStatus('OFFLINE')}
            disabled={driver?.status === 'OFFLINE'}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-slate-700 hover:bg-slate-800 text-white text-xs font-semibold disabled:opacity-40"
          >
            <Power className="w-3.5 h-3.5" />
            Go Offline
          </button>
          <button
            onClick={loadDriverConsole}
            className="p-2 rounded-lg border border-slate-300 bg-white hover:bg-slate-50 text-slate-700"
            title="Refresh"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </div>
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

      {/* Driver Summary Cards */}
      {driver && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
            <p className="text-xs font-semibold uppercase text-slate-400">Driver Profile</p>
            <p className="text-lg font-bold text-slate-900 mt-1">{driver.name}</p>
            <p className="text-xs text-slate-500 mt-0.5">ID: {driver.driver_code}</p>
            <div className="mt-3">
              <StatusBadge value={driver.status} />
            </div>
          </div>

          <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
            <div className="flex items-center justify-between">
              <p className="text-xs font-semibold uppercase text-slate-400">Vehicle</p>
              <Car className="w-4 h-4 text-navy-800" />
            </div>
            <p className="text-lg font-bold text-slate-900 mt-1">{driver.vehicle_type}</p>
            <p className="text-xs text-slate-500 mt-0.5">{driver.vehicle_number}</p>
            <p className="text-xs text-slate-500 mt-2">Rating: ★ {driver.rating}</p>
          </div>

          <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
            <div className="flex items-center justify-between">
              <p className="text-xs font-semibold uppercase text-slate-400">Current Zone</p>
              <MapPin className="w-4 h-4 text-blue-600" />
            </div>
            <p className="text-lg font-bold text-slate-900 mt-1">
              {driver.current_zone_name || 'Unassigned'}
            </p>
            <p className="text-xs text-slate-500 mt-1">
              Allocation Status:{' '}
              {activeAlloc ? <StatusBadge value={activeAlloc.status} /> : 'No active assignment'}
            </p>
          </div>

          <div className="bg-navy-900 text-white rounded-xl p-5 shadow-sm">
            <div className="flex items-center justify-between">
              <p className="text-xs font-semibold uppercase text-slate-300">
                Top High-Demand Zone
              </p>
              <Flame className="w-4 h-4 text-red-400" />
            </div>
            <p className="text-lg font-bold mt-1">{topHotspot?.zone_name || '—'}</p>
            <p className="text-xs text-slate-300 mt-1">
              Predicted demand: <strong>{topHotspot?.predicted_demand ?? '—'}</strong> (
              {topHotspot?.demand_level || 'N/A'})
            </p>
          </div>
        </div>
      )}

      {/* Active Allocation Action Panel */}
      <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
        <h2 className="text-sm font-bold text-slate-900 mb-3">Current Allocation Assignment</h2>
        {!activeAlloc ? (
          <p className="text-xs text-slate-500">
            No pending or active zone allocation right now. When Fleet Admin approves an allocation for you, it will appear here.
          </p>
        ) : (
          <div className="p-4 rounded-xl bg-blue-50/70 border border-blue-200 flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div className="space-y-1">
              <div className="flex items-center gap-2">
                <span className="text-base font-bold text-slate-900">
                  Target Zone: {activeAlloc.zone_name}
                </span>
                <StatusBadge value={activeAlloc.status} />
              </div>
              <p className="text-xs text-slate-600">{activeAlloc.reason}</p>
              {activeAlloc.distance_km != null && (
                <p className="text-xs text-slate-500">Estimated distance: {activeAlloc.distance_km} km</p>
              )}
            </div>

            {activeAlloc.status === 'PENDING_DRIVER' && (
              <div className="flex items-center gap-2 shrink-0">
                <button
                  onClick={() => respondAllocation(activeAlloc.id, 'ACCEPT')}
                  className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold"
                >
                  <Check className="w-4 h-4" />
                  Accept Allocation
                </button>
                <button
                  onClick={() => respondAllocation(activeAlloc.id, 'REJECT')}
                  className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-white hover:bg-slate-100 text-red-700 border border-red-200 text-xs font-semibold"
                >
                  <X className="w-4 h-4" />
                  Reject Allocation
                </button>
              </div>
            )}
          </div>
        )}
      </div>

      {/* Assigned Rides & Notifications */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Ride Information */}
        <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
          <div className="flex items-center gap-2 mb-4">
            <Route className="w-4 h-4 text-navy-800" />
            <h2 className="text-sm font-bold text-slate-900">Assigned Rides</h2>
          </div>
          {!data?.rides?.length ? (
            <p className="text-xs text-slate-500">No rides assigned yet.</p>
          ) : (
            <div className="space-y-3">
              {data.rides.map((r) => (
                <div
                  key={r.id}
                  className="p-3.5 rounded-lg border border-slate-200 bg-slate-50/70 space-y-2 text-xs"
                >
                  <div className="flex items-center justify-between">
                    <span className="font-bold text-slate-900">
                      {r.booking_id} • {r.pickup_location_name} → {r.drop_location_name}
                    </span>
                    <StatusBadge value={r.booking_status} />
                  </div>
                  <p className="text-slate-500">
                    {r.ride_date} ({String(r.ride_hour).padStart(2, '0')}:00) • {r.ride_distance} km
                    {r.booking_value ? ` • ₹${r.booking_value}` : ''}
                  </p>
                  {['Assigned', 'In Progress'].includes(r.booking_status) && (
                    <div className="flex flex-wrap gap-2 pt-1">
                      {r.booking_status === 'Assigned' && (
                        <button
                          onClick={() => updateRideStatus(r.id, 'In Progress')}
                          className="px-2.5 py-1 rounded bg-blue-600 hover:bg-blue-700 text-white font-semibold"
                        >
                          Start Trip
                        </button>
                      )}
                      <button
                        onClick={() => updateRideStatus(r.id, 'Completed')}
                        className="px-2.5 py-1 rounded bg-emerald-600 hover:bg-emerald-700 text-white font-semibold"
                      >
                        Mark Completed
                      </button>
                      <button
                        onClick={() => updateRideStatus(r.id, 'Cancelled by Driver')}
                        className="px-2.5 py-1 rounded bg-white border border-red-200 text-red-700 hover:bg-red-50 font-semibold"
                      >
                        Cancel Ride
                      </button>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Driver Notifications */}
        <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
          <div className="flex items-center gap-2 mb-4">
            <Bell className="w-4 h-4 text-navy-800" />
            <h2 className="text-sm font-bold text-slate-900">Notifications</h2>
          </div>
          {!data?.notifications?.length ? (
            <p className="text-xs text-slate-500">No notifications yet.</p>
          ) : (
            <div className="space-y-2.5 max-h-80 overflow-y-auto">
              {data.notifications.map((n) => (
                <div
                  key={n.id}
                  onClick={() => !n.is_read && markRead(n.id)}
                  className={`p-3 rounded-lg border text-xs cursor-pointer ${
                    n.is_read ? 'bg-slate-50 border-slate-200' : 'bg-blue-50 border-blue-200'
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <p className="font-semibold text-slate-900">{n.title}</p>
                    {!n.is_read && (
                      <span className="text-[10px] font-bold text-blue-700 uppercase">Unread</span>
                    )}
                  </div>
                  <p className="text-slate-600 mt-0.5">{n.message}</p>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
