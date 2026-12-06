import { useEffect, useState } from 'react'
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { AlertTriangle, Cpu, Sparkles } from 'lucide-react'
import { apiRequest } from '../services/api'
import { StatusBadge } from '../components/StatusBadge'

const EVENTS = [
  'Normal Day',
  'Monsoon',
  'Wedding_Season',
  'Navratri',
  'Monsoon_Sales',
  'Diwali',
  'Festive_Sales',
  'New Year',
]

export function DemandPredictionPage() {
  const [zones, setZones] = useState([])
  const [modelInfo, setModelInfo] = useState(null)
  const [history, setHistory] = useState([])
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const [form, setForm] = useState({
    target_date: new Date().toISOString().slice(0, 10),
    target_hour: 18,
    zone_id: '',
    event_type: 'Normal Day',
    ncr_tier: 'Tier5_Peak',
  })

  const loadInitial = async () => {
    try {
      const [zonesRes, infoRes, histRes] = await Promise.all([
        apiRequest('/api/hotspots/zones'),
        apiRequest('/api/predictions/model-info'),
        apiRequest('/api/predictions/history?limit=25'),
      ])
      setZones(zonesRes)
      setModelInfo(infoRes)
      setHistory(histRes)
    } catch (err) {
      setError(err.message || 'Unable to load ML model metadata')
    }
  }

  useEffect(() => {
    loadInitial()
  }, [])

  const handlePredict = async (e) => {
    e.preventDefault()
    setLoading(true)
    setError('')
    try {
      const payload = {
        target_date: form.target_date,
        target_hour: Number(form.target_hour),
        zone_id: form.zone_id ? Number(form.zone_id) : null,
        event_type: form.event_type,
        ncr_tier: form.ncr_tier || null,
      }
      const res = await apiRequest('/api/predictions/generate', {
        method: 'POST',
        body: JSON.stringify(payload),
      })
      setResult(res)
      const histRes = await apiRequest('/api/predictions/history?limit=25')
      setHistory(histRes)
    } catch (err) {
      setError(err.message || 'Prediction request failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">AI Taxi Demand Prediction</h1>
        <p className="text-sm text-slate-500 mt-0.5">
          Real Scikit-learn Random Forest Regressor (30 trees, max depth 8) trained on historical NCR 2024 rides.
        </p>
      </div>

      {/* Explicit Academic Transparency Banner */}
      <div className="bg-amber-50 border border-amber-200 rounded-xl p-4 flex items-start gap-3">
        <AlertTriangle className="w-5 h-5 text-amber-600 shrink-0 mt-0.5" />
        <div className="text-xs text-amber-900 space-y-1">
          <p className="font-semibold">Geographic Context Distinction (NCR Model vs. Pune Pilot)</p>
          <p>
            {modelInfo?.validation_disclaimer ||
              'Model trained and evaluated exclusively on historical NCR 2024 ride data. Pune zone forecasts are simulated demonstration scenarios and are not validated on actual Pune trip logs.'}
          </p>
        </div>
      </div>

      {/* Model Evaluation Card (Real Metrics from model_metadata.json) */}
      {modelInfo && (
        <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
          <div className="flex items-center gap-2 mb-3">
            <Cpu className="w-4 h-4 text-navy-800" />
            <h2 className="text-sm font-bold text-slate-900">
              Trained Model Specifications &amp; NCR Test-Split Metrics
            </h2>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-4 text-xs">
            <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
              <p className="text-slate-500">Algorithm</p>
              <p className="font-bold text-slate-900 mt-1">Random Forest (30, d=8)</p>
            </div>
            <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
              <p className="text-slate-500">NCR Test MAE</p>
              <p className="font-bold text-slate-900 mt-1">
                {modelInfo.evaluation_metrics_ncr_test_split.mae}
              </p>
            </div>
            <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
              <p className="text-slate-500">NCR Test RMSE</p>
              <p className="font-bold text-slate-900 mt-1">
                {modelInfo.evaluation_metrics_ncr_test_split.rmse}
              </p>
            </div>
            <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
              <p className="text-slate-500">NCR Test R²</p>
              <p className="font-bold text-slate-900 mt-1">
                {modelInfo.evaluation_metrics_ncr_test_split.r2}
              </p>
            </div>
            <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
              <p className="text-slate-500">Medium Threshold (P40)</p>
              <p className="font-bold text-slate-900 mt-1">
                ≥ {modelInfo.demand_thresholds.medium_min_inclusive}
              </p>
            </div>
            <div className="p-3 rounded-lg bg-slate-50 border border-slate-200">
              <p className="text-slate-500">High Threshold (P75)</p>
              <p className="font-bold text-slate-900 mt-1">
                ≥ {modelInfo.demand_thresholds.high_min_inclusive}
              </p>
            </div>
          </div>
        </div>
      )}

      {/* Prediction Form */}
      <form
        onSubmit={handlePredict}
        className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-4 items-end"
      >
        <div>
          <label className="block text-xs font-semibold text-slate-600 mb-1.5">Target Date</label>
          <input
            type="date"
            required
            value={form.target_date}
            onChange={(e) => setForm((f) => ({ ...f, target_date: e.target.value }))}
            className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg"
          />
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-600 mb-1.5">Time Hour</label>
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
          <label className="block text-xs font-semibold text-slate-600 mb-1.5">Pune Pilot Zone</label>
          <select
            value={form.zone_id}
            onChange={(e) => setForm((f) => ({ ...f, zone_id: e.target.value }))}
            className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
          >
            <option value="">All 10 Pune Zones</option>
            {zones.map((z) => (
              <option key={z.id} value={z.id}>
                {z.name}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-600 mb-1.5">Event Scenario</label>
          <select
            value={form.event_type}
            onChange={(e) => setForm((f) => ({ ...f, event_type: e.target.value }))}
            className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
          >
            {EVENTS.map((ev) => (
              <option key={ev} value={ev}>
                {ev}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-xs font-semibold text-slate-600 mb-1.5">
            Direct NCR Benchmark Tier
          </label>
          <select
            value={form.ncr_tier}
            onChange={(e) => setForm((f) => ({ ...f, ncr_tier: e.target.value }))}
            className="w-full px-3 py-2 text-sm border border-slate-300 rounded-lg bg-white"
          >
            <option value="Tier5_Peak">NCR Tier5_Peak</option>
            <option value="Tier4_High">NCR Tier4_High</option>
            <option value="Tier3_Mid">NCR Tier3_Mid</option>
            <option value="Tier2_MidLow">NCR Tier2_MidLow</option>
            <option value="Tier1_Low">NCR Tier1_Low</option>
          </select>
        </div>

        <button
          type="submit"
          disabled={loading}
          className="inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-lg bg-navy-900 hover:bg-navy-800 text-white text-sm font-semibold disabled:opacity-60"
        >
          <Sparkles className="w-4 h-4" />
          {loading ? 'Predicting...' : 'Predict Demand'}
        </button>
      </form>

      {error && (
        <div className="p-4 rounded-xl bg-red-50 border border-red-200 text-sm text-red-700">
          {error}
        </div>
      )}

      {/* Results + Forecast Chart */}
      {result && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-sm font-bold text-slate-900">
                Predicted Zone Demand ({form.target_date} • {String(form.target_hour).padStart(2, '0')}:00)
              </h3>
              {result.ncr_direct_prediction && (
                <span className="text-xs font-medium text-slate-600">
                  NCR {result.ncr_direct_prediction.zone_code}:{' '}
                  <strong>{result.ncr_direct_prediction.predicted_demand}</strong> (
                  {result.ncr_direct_prediction.demand_level})
                </span>
              )}
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-xs text-left">
                <thead className="border-b border-slate-200 text-slate-500 uppercase">
                  <tr>
                    <th className="py-2 pr-3">Zone</th>
                    <th className="py-2 pr-3">Raw NCR RF</th>
                    <th className="py-2 pr-3">Scenario Demand</th>
                    <th className="py-2 pr-3">Level</th>
                    <th className="py-2">Context</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {result.predictions.map((p) => (
                    <tr key={p.id}>
                      <td className="py-2.5 pr-3 font-semibold text-slate-900">{p.zone_name}</td>
                      <td className="py-2.5 pr-3 text-slate-600 tabular-nums">
                        {p.raw_ncr_model_prediction}
                      </td>
                      <td className="py-2.5 pr-3 font-bold text-slate-900 tabular-nums">
                        {p.predicted_demand}
                      </td>
                      <td className="py-2.5 pr-3">
                        <StatusBadge value={p.demand_level} />
                      </td>
                      <td className="py-2.5">
                        <StatusBadge value={p.context_type} label="Simulated Pune" />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
            <h3 className="text-sm font-bold text-slate-900 mb-1">
              24-Hour Demand Forecast Curve — {result.hourly_forecast_zone}
            </h3>
            <p className="text-xs text-slate-500 mb-4">
              Hourly RF model output across 00:00–23:00 for {form.target_date} ({form.event_type})
            </p>
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={result.hourly_forecast}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="hour" tick={{ fontSize: 11 }} interval={2} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Line
                    type="monotone"
                    dataKey="predicted_demand"
                    name="Simulated Pune Scenario"
                    stroke="#2563eb"
                    strokeWidth={2.5}
                    dot={false}
                  />
                  <Line
                    type="monotone"
                    dataKey="raw_ncr_prediction"
                    name="Raw NCR Model Output"
                    stroke="#64748b"
                    strokeWidth={2}
                    strokeDasharray="4 4"
                    dot={false}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      )}

      {/* Prediction History */}
      <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
        <h3 className="text-sm font-bold text-slate-900 mb-4">Prediction History</h3>
        {history.length === 0 ? (
          <p className="text-xs text-slate-500">
            No predictions generated yet. Select a date/time above and click Predict Demand.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="border-b border-slate-200 text-slate-500 uppercase">
                <tr>
                  <th className="py-2 pr-3">Date</th>
                  <th className="py-2 pr-3">Hour</th>
                  <th className="py-2 pr-3">Zone</th>
                  <th className="py-2 pr-3">Event</th>
                  <th className="py-2 pr-3">Predicted Demand</th>
                  <th className="py-2 pr-3">Classification</th>
                  <th className="py-2">Model</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {history.map((h) => (
                  <tr key={h.id}>
                    <td className="py-2.5 pr-3 text-slate-700">{h.target_date}</td>
                    <td className="py-2.5 pr-3 text-slate-700">
                      {String(h.target_hour).padStart(2, '0')}:00
                    </td>
                    <td className="py-2.5 pr-3 font-semibold text-slate-900">{h.zone_name}</td>
                    <td className="py-2.5 pr-3 text-slate-600">{h.event_type}</td>
                    <td className="py-2.5 pr-3 font-bold text-slate-900 tabular-nums">
                      {h.predicted_demand}
                    </td>
                    <td className="py-2.5 pr-3">
                      <StatusBadge value={h.demand_level} />
                    </td>
                    <td className="py-2.5 text-slate-500">{h.model_version}</td>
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
