import { useCallback, useEffect, useRef, useState } from 'react'
import L from 'leaflet'
import { Info, MapPin, RefreshCw } from 'lucide-react'
import { apiRequest } from '../services/api'
import { StatusBadge } from '../components/StatusBadge'

const COLOR_HEX = {
  HIGH: '#dc2626',
  MEDIUM: '#f97316',
  LOW: '#16a34a',
}

export function HotspotMapPage() {
  const mapContainerRef = useRef(null)
  const mapInstanceRef = useRef(null)
  const layerGroupRef = useRef(null)

  const [hotspots, setHotspots] = useState([])
  const [meta, setMeta] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [filters, setFilters] = useState({
    target_date: new Date().toISOString().slice(0, 10),
    target_hour: 18,
    demand_level: '',
  })

  const fetchHotspots = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const qs = new URLSearchParams()
      qs.set('target_date', filters.target_date)
      qs.set('target_hour', String(filters.target_hour))
      if (filters.demand_level) qs.set('demand_level', filters.demand_level)
      const data = await apiRequest(`/api/hotspots?${qs.toString()}`)
      setHotspots(data.hotspots || [])
      setMeta(data)
    } catch (err) {
      setError(err.message || 'Failed to load hotspot data')
    } finally {
      setLoading(false)
    }
  }, [filters])

  useEffect(() => {
    fetchHotspots()
  }, [fetchHotspots])

  // Initialize Leaflet map once
  useEffect(() => {
    if (!mapContainerRef.current || mapInstanceRef.current) return
    const map = L.map(mapContainerRef.current).setView([18.545, 73.84], 12)
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; OpenStreetMap contributors',
    }).addTo(map)
    layerGroupRef.current = L.layerGroup().addTo(map)
    mapInstanceRef.current = map

    return () => {
      map.remove()
      mapInstanceRef.current = null
    }
  }, [])

  // Render hotspot circle markers whenever hotspots update
  useEffect(() => {
    const group = layerGroupRef.current
    if (!group) return
    group.clearLayers()

    hotspots.forEach((h) => {
      const color = COLOR_HEX[h.demand_level] || '#2563eb'
      const radius = Math.max(12, Math.min(30, 10 + h.predicted_demand * 2.2))

      const circle = L.circleMarker([h.latitude, h.longitude], {
        radius,
        color,
        fillColor: color,
        fillOpacity: 0.45,
        weight: 2.5,
      })

      circle.bindPopup(`
        <div style="min-width:190px;font-family:sans-serif;font-size:12px;">
          <div style="font-weight:700;font-size:13px;margin-bottom:4px;">${h.zone_name}</div>
          <div><strong>Demand Category:</strong> ${h.demand_level}</div>
          <div><strong>Predicted Demand:</strong> ${h.predicted_demand}</div>
          <div><strong>Available Drivers:</strong> ${h.available_drivers}</div>
          <div><strong>Assigned Drivers:</strong> ${h.assigned_drivers}</div>
          <div style="margin-top:4px;color:#475569;font-size:11px;">Simulated Pune Pilot Zone</div>
        </div>
      `)
      circle.addTo(group)
    })
  }, [hotspots])

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Pune Demand Hotspot Map</h1>
          <p className="text-sm text-slate-500 mt-0.5">
            Interactive Leaflet + OpenStreetMap zone visualization for simulated Pune pilot demand.
          </p>
        </div>

        <button
          onClick={fetchHotspots}
          disabled={loading}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-navy-900 hover:bg-navy-800 text-white text-sm font-medium self-start"
        >
          <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          Update Map
        </button>
      </div>

      {/* Filters & Legend */}
      <div className="bg-white border border-slate-200 rounded-xl p-4 shadow-sm flex flex-col lg:flex-row lg:items-end justify-between gap-4">
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 flex-1">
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
            <label className="block text-xs font-semibold text-slate-500 mb-1">Time Hour</label>
            <select
              value={filters.target_hour}
              onChange={(e) => setFilters((f) => ({ ...f, target_hour: Number(e.target.value) }))}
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
            <label className="block text-xs font-semibold text-slate-500 mb-1">Demand Level</label>
            <select
              value={filters.demand_level}
              onChange={(e) => setFilters((f) => ({ ...f, demand_level: e.target.value }))}
              className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
            >
              <option value="">All Levels</option>
              <option value="HIGH">High Demand (Red)</option>
              <option value="MEDIUM">Medium Demand (Orange)</option>
              <option value="LOW">Low Demand (Green)</option>
            </select>
          </div>
        </div>

        <div className="flex items-center gap-4 text-xs font-medium text-slate-700 pt-2 lg:pt-0">
          <span className="inline-flex items-center gap-1.5">
            <span className="w-3 h-3 rounded-full bg-red-600" /> High
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="w-3 h-3 rounded-full bg-orange-500" /> Medium
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="w-3 h-3 rounded-full bg-green-600" /> Low
          </span>
        </div>
      </div>

      <div className="bg-blue-50 border border-blue-200 rounded-xl p-3.5 flex items-center gap-2.5 text-xs text-blue-900">
        <Info className="w-4 h-4 text-blue-600 shrink-0" />
        <span>
          <strong>Simulation Notice:</strong> Zone coordinates and driver counts represent simulated Pune
          demonstration scenarios; demand levels are projected using the NCR-trained Random Forest model
          ({meta?.model_version || 'rf-ncr-v1'}).
        </span>
      </div>

      {error && (
        <div className="p-4 rounded-xl bg-red-50 border border-red-200 text-sm text-red-700">
          {error}
        </div>
      )}

      {/* Map + Zone Breakdown */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        <div className="xl:col-span-2 bg-white border border-slate-200 rounded-xl p-3 shadow-sm">
          <div ref={mapContainerRef} className="w-full h-[480px] rounded-lg" />
        </div>

        <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm overflow-y-auto max-h-[506px]">
          <div className="flex items-center gap-2 mb-4">
            <MapPin className="w-4 h-4 text-navy-800" />
            <h3 className="text-sm font-bold text-slate-900">Zone Hotspot Ranking</h3>
          </div>
          <div className="space-y-3">
            {hotspots.length === 0 ? (
              <p className="text-xs text-slate-500">No zones match the selected filter.</p>
            ) : (
              hotspots.map((h) => (
                <div
                  key={h.zone_id}
                  className="p-3 rounded-lg border border-slate-200 hover:border-slate-300 transition-colors"
                >
                  <div className="flex items-center justify-between gap-2">
                    <p className="text-sm font-semibold text-slate-900">{h.zone_name}</p>
                    <StatusBadge value={h.demand_level} />
                  </div>
                  <div className="mt-2 grid grid-cols-3 gap-2 text-xs text-slate-600">
                    <div>
                      <span className="text-slate-400 block">Demand</span>
                      <strong className="text-slate-900">{h.predicted_demand}</strong>
                    </div>
                    <div>
                      <span className="text-slate-400 block">Available</span>
                      <strong className="text-emerald-700">{h.available_drivers}</strong>
                    </div>
                    <div>
                      <span className="text-slate-400 block">Assigned</span>
                      <strong className="text-blue-700">{h.assigned_drivers}</strong>
                    </div>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
