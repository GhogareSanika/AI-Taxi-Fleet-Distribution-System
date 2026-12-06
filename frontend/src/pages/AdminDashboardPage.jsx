import { useCallback, useEffect, useState } from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import {
  Activity,
  Bell,
  Car,
  CheckCircle2,
  Flame,
  RefreshCw,
  Route,
  TrendingUp,
  UserCheck,
  Users,
  UserX,
  XCircle,
} from 'lucide-react'
import { apiRequest } from '../services/api'
import { StatCard } from '../components/StatCard'
import { StatusBadge } from '../components/StatusBadge'

const PIE_COLORS = ['#0f1b36', '#2563eb', '#10b981', '#f59e0b', '#ef4444']

export function AdminDashboardPage() {
  const [stats, setStats] = useState(null)
  const [analytics, setAnalytics] = useState(null)
  const [zones, setZones] = useState([])
  const [notifications, setNotifications] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const [filters, setFilters] = useState({
    data_source: 'ALL',
    target_date: '',
    target_hour: '18',
    zone_id: '',
    demand_level: '',
  })

  const loadData = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const qs = new URLSearchParams()
      qs.set('data_source', filters.data_source)
      if (filters.target_date) qs.set('target_date', filters.target_date)
      if (filters.target_hour !== '') qs.set('target_hour', filters.target_hour)
      if (filters.zone_id) qs.set('zone_id', filters.zone_id)
      if (filters.demand_level) qs.set('demand_level', filters.demand_level)

      const analyticsQs = new URLSearchParams()
      analyticsQs.set(
        'data_source',
        filters.data_source === 'ALL' ? 'HISTORICAL_NCR' : filters.data_source
      )
      if (filters.target_date) analyticsQs.set('target_date', filters.target_date)
      if (filters.zone_id) analyticsQs.set('zone_id', filters.zone_id)

      const [statsRes, analyticsRes, zonesRes, notifRes] = await Promise.all([
        apiRequest(`/api/dashboard/stats?${qs.toString()}`),
        apiRequest(`/api/dashboard/analytics?${analyticsQs.toString()}`),
        apiRequest('/api/hotspots/zones'),
        apiRequest('/api/notifications'),
      ])
      setStats(statsRes)
      setAnalytics(analyticsRes)
      setZones(zonesRes)
      setNotifications(notifRes)
    } catch (err) {
      setError(err.message || 'Failed to load dashboard data')
    } finally {
      setLoading(false)
    }
  }, [filters])

  useEffect(() => {
    loadData()
  }, [loadData])

  const markAllRead = async () => {
    await apiRequest('/api/notifications/read-all', { method: 'POST' })
    setNotifications((prev) => prev.map((n) => ({ ...n, is_read: true })))
  }

  const s = stats?.summary || {}
  const recent = stats?.recent_activity || {}

  return (
    <div className="space-y-6">
      {/* Header & Filters */}
      <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Fleet Operations Dashboard</h1>
          <p className="text-sm text-slate-500 mt-0.5">
            Live SQLite fleet telemetry, NCR historical analytics, and Random Forest demand outlook.
          </p>
        </div>

        <button
          onClick={loadData}
          disabled={loading}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-navy-900 hover:bg-navy-800 text-white text-sm font-medium self-start"
        >
          <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          Refresh Data
        </button>
      </div>

      {/* Filter Bar */}
      <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-sm grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
        <div>
          <label className="block text-xs font-semibold text-slate-500 mb-1">Ride Source</label>
          <select
            value={filters.data_source}
            onChange={(e) => setFilters((f) => ({ ...f, data_source: e.target.value }))}
            className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
          >
            <option value="ALL">All Sources (NCR + Pune Sim)</option>
            <option value="HISTORICAL_NCR">Historical NCR (2024)</option>
            <option value="SIMULATED_PUNE">Simulated Pune Pilot</option>
          </select>
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-500 mb-1">Date</label>
          <input
            type="date"
            value={filters.target_date}
            onChange={(e) => setFilters((f) => ({ ...f, target_date: e.target.value }))}
            className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
          />
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-500 mb-1">Hour (0–23)</label>
          <select
            value={filters.target_hour}
            onChange={(e) => setFilters((f) => ({ ...f, target_hour: e.target.value }))}
            className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
          >
            {Array.from({ length: 24 }, (_, h) => (
              <option key={h} value={String(h)}>
                {String(h).padStart(2, '0')}:00
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-500 mb-1">Pune Zone</label>
          <select
            value={filters.zone_id}
            onChange={(e) => setFilters((f) => ({ ...f, zone_id: e.target.value }))}
            className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
          >
            <option value="">All Pune Zones</option>
            {zones.map((z) => (
              <option key={z.id} value={z.id}>
                {z.name}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-500 mb-1">Demand Level</label>
          <select
            value={filters.demand_level}
            onChange={(e) => setFilters((f) => ({ ...f, demand_level: e.target.value }))}
            className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
          >
            <option value="">All Levels</option>
            <option value="HIGH">High Demand</option>
            <option value="MEDIUM">Medium Demand</option>
            <option value="LOW">Low Demand</option>
          </select>
        </div>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-red-50 border border-red-200 text-sm text-red-700">
          {error}
        </div>
      )}

      {/* 9 Required Summary Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5 gap-4">
        <StatCard
          title="Total Drivers"
          value={s.total_drivers ?? '—'}
          subtitle="Registered Pune sim fleet"
          icon={Users}
          accent="navy"
        />
        <StatCard
          title="Available Drivers"
          value={s.available_drivers ?? '—'}
          subtitle="Ready for dispatch"
          icon={UserCheck}
          accent="emerald"
        />
        <StatCard
          title="Busy Drivers"
          value={s.busy_drivers ?? '—'}
          subtitle="On active trips"
          icon={Car}
          accent="amber"
        />
        <StatCard
          title="Offline Drivers"
          value={s.offline_drivers ?? '—'}
          subtitle="Inactive shift"
          icon={UserX}
          accent="slate"
        />
        <StatCard
          title="Predicted Demand"
          value={s.predicted_taxi_demand ?? '—'}
          subtitle={`Hour ${String(filters.target_hour).padStart(2, '0')}:00 (Pune sim)`}
          icon={TrendingUp}
          accent="blue"
        />
        <StatCard
          title="High-Demand Zones"
          value={s.high_demand_zones ?? '—'}
          subtitle="Hotspots above P75 threshold"
          icon={Flame}
          accent="red"
        />
        <StatCard
          title="Total Rides"
          value={s.total_rides?.toLocaleString() ?? '—'}
          subtitle={`Filter: ${filters.data_source}`}
          icon={Route}
          accent="navy"
        />
        <StatCard
          title="Completed Rides"
          value={s.completed_rides?.toLocaleString() ?? '—'}
          subtitle="Successfully fulfilled"
          icon={CheckCircle2}
          accent="emerald"
        />
        <StatCard
          title="Cancelled / Unserved"
          value={s.cancelled_rides?.toLocaleString() ?? '—'}
          subtitle="Cancelled / No Driver / Incomplete"
          icon={XCircle}
          accent="red"
        />
      </div>

      {/* Analytics Charts Grid */}
      {analytics && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* 1. Hourly Taxi Demand */}
          <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
            <h3 className="text-sm font-bold text-slate-900 mb-1">Hourly Taxi Demand</h3>
            <p className="text-xs text-slate-500 mb-4">
              Aggregated ride volume by hour of day ({analytics.data_source})
            </p>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={analytics.hourly_demand}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="hour" tick={{ fontSize: 11 }} interval={2} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Line
                    type="monotone"
                    dataKey="rides"
                    stroke="#0f1b36"
                    strokeWidth={2.5}
                    dot={false}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* 2. Predicted vs Historical Demand */}
          <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
            <h3 className="text-sm font-bold text-slate-900 mb-1">
              Predicted vs. Historical Demand (NCR Comparable)
            </h3>
            <p className="text-xs text-slate-500 mb-4">{analytics.comparison_note}</p>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={analytics.predicted_vs_historical}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="hour" tick={{ fontSize: 11 }} interval={2} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Legend wrapperStyle={{ fontSize: 12 }} />
                  <Line
                    type="monotone"
                    dataKey="historical_ncr_tier_avg"
                    name="NCR Historical Avg"
                    stroke="#64748b"
                    strokeWidth={2}
                    dot={false}
                  />
                  <Line
                    type="monotone"
                    dataKey="rf_predicted_ncr_tier"
                    name="RF Predicted"
                    stroke="#2563eb"
                    strokeWidth={2.5}
                    dot={false}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* 3. Daily Demand Trends */}
          <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
            <h3 className="text-sm font-bold text-slate-900 mb-1">Daily Demand Trends</h3>
            <p className="text-xs text-slate-500 mb-4">Most recent 20 active dates</p>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={analytics.daily_demand}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="date" tick={{ fontSize: 10 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="rides" fill="#162447" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* 4. Demand by Pickup Location */}
          <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
            <h3 className="text-sm font-bold text-slate-900 mb-1">Top Pickup Locations</h3>
            <p className="text-xs text-slate-500 mb-4">Highest volume pickup zones</p>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={analytics.demand_by_location} layout="vertical" margin={{ left: 30 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis type="number" tick={{ fontSize: 11 }} />
                  <YAxis dataKey="location" type="category" width={110} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="rides" fill="#2563eb" radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* 5. Completed vs Cancelled Rides */}
          <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
            <h3 className="text-sm font-bold text-slate-900 mb-1">Completed vs. Cancelled Rides</h3>
            <p className="text-xs text-slate-500 mb-4">Booking outcome distribution</p>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={analytics.completed_vs_cancelled}
                    dataKey="count"
                    nameKey="status"
                    cx="50%"
                    cy="50%"
                    innerRadius={52}
                    outerRadius={88}
                    paddingAngle={2}
                  >
                    {analytics.completed_vs_cancelled.map((entry, idx) => (
                      <Cell key={entry.status} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                  <Legend wrapperStyle={{ fontSize: 11 }} />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* 6. Driver Availability Distribution */}
          <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
            <h3 className="text-sm font-bold text-slate-900 mb-1">
              Driver Availability Distribution
            </h3>
            <p className="text-xs text-slate-500 mb-4">Live simulated Pune driver status counts</p>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={analytics.driver_availability}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="status" tick={{ fontSize: 12 }} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="count" radius={[6, 6, 0, 0]}>
                    {analytics.driver_availability.map((entry) => (
                      <Cell
                        key={entry.status}
                        fill={
                          entry.status === 'AVAILABLE'
                            ? '#10b981'
                            : entry.status === 'BUSY'
                            ? '#f59e0b'
                            : '#64748b'
                        }
                      />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      )}

      {/* Recent Activity & Notifications */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Recent Rides */}
        <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-sm font-bold text-slate-900">Recent Rides</h3>
            <Activity className="w-4 h-4 text-slate-400" />
          </div>
          <div className="space-y-2.5">
            {(recent.recent_rides || []).map((r) => (
              <div
                key={r.id}
                className="flex items-center justify-between py-2 border-b border-slate-100 last:border-0 text-xs"
              >
                <div className="min-w-0 pr-3">
                  <p className="font-semibold text-slate-800 truncate">
                    {r.booking_id} • {r.pickup} → {r.drop}
                  </p>
                  <p className="text-slate-500">
                    {r.ride_date} ({String(r.ride_hour).padStart(2, '0')}:00) • {r.data_source}
                  </p>
                </div>
                <StatusBadge value={r.booking_status} />
              </div>
            ))}
          </div>
        </div>

        {/* Notifications */}
        <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-2">
              <Bell className="w-4 h-4 text-navy-800" />
              <h3 className="text-sm font-bold text-slate-900">Fleet Notifications</h3>
            </div>
            <button
              onClick={markAllRead}
              className="text-xs font-medium text-blue-600 hover:underline"
            >
              Mark all read
            </button>
          </div>
          <div className="space-y-2.5 max-h-72 overflow-y-auto">
            {notifications.length === 0 ? (
              <p className="text-xs text-slate-500">No notifications yet.</p>
            ) : (
              notifications.map((n) => (
                <div
                  key={n.id}
                  className={`p-3 rounded-lg border text-xs ${
                    n.is_read ? 'bg-slate-50 border-slate-200' : 'bg-blue-50/60 border-blue-200'
                  }`}
                >
                  <p className="font-semibold text-slate-900">{n.title}</p>
                  <p className="text-slate-600 mt-0.5">{n.message}</p>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Recent Driver Allocations */}
        <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
          <h3 className="text-sm font-bold text-slate-900 mb-4">Recent Driver Allocations</h3>
          {(recent.recent_allocations || []).length === 0 ? (
            <p className="text-xs text-slate-500">
              No allocation decisions recorded yet. Visit Driver Allocation to generate and approve moves.
            </p>
          ) : (
            <div className="space-y-2.5">
              {recent.recent_allocations.map((a) => (
                <div
                  key={a.id}
                  className="flex items-center justify-between py-2 border-b border-slate-100 last:border-0 text-xs"
                >
                  <div>
                    <p className="font-semibold text-slate-800">
                      {a.driver} → {a.zone}
                    </p>
                    <p className="text-slate-500">{a.notes}</p>
                  </div>
                  <StatusBadge value={a.action} />
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Latest Predictions & Driver Status */}
        <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
          <h3 className="text-sm font-bold text-slate-900 mb-4">
            Recent Driver Status & Prediction Updates
          </h3>
          <div className="space-y-2.5">
            {(recent.recent_driver_updates || []).map((d) => (
              <div
                key={d.id}
                className="flex items-center justify-between py-1.5 border-b border-slate-100 last:border-0 text-xs"
              >
                <div>
                  <span className="font-semibold text-slate-800">{d.name}</span>{' '}
                  <span className="text-slate-500">({d.driver_code})</span>
                  <span className="text-slate-400"> • {d.zone}</span>
                </div>
                <StatusBadge value={d.status} />
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}
