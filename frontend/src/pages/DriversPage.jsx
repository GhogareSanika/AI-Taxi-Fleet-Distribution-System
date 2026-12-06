import { useEffect, useState } from 'react'
import { Edit3, History, Plus, X } from 'lucide-react'
import { apiRequest } from '../services/api'
import { StatusBadge } from '../components/StatusBadge'

const EMPTY_FORM = {
  driver_code: '',
  name: '',
  phone: '',
  vehicle_type: 'Go Sedan',
  vehicle_number: '',
  status: 'AVAILABLE',
  current_zone_id: '',
  rating: 4.7,
}

export function DriversPage() {
  const [drivers, setDrivers] = useState([])
  const [zones, setZones] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [modalMode, setModalMode] = useState(null) // 'add' | 'edit' | null
  const [editingId, setEditingId] = useState(null)
  const [form, setForm] = useState(EMPTY_FORM)
  const [historyModal, setHistoryModal] = useState(null)

  const loadDrivers = async () => {
    setLoading(true)
    setError('')
    try {
      const [drvRes, zoneRes] = await Promise.all([
        apiRequest('/api/drivers'),
        apiRequest('/api/hotspots/zones'),
      ])
      setDrivers(drvRes)
      setZones(zoneRes)
    } catch (err) {
      setError(err.message || 'Failed to load drivers')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadDrivers()
  }, [])

  const openAdd = () => {
    setForm({ ...EMPTY_FORM, current_zone_id: zones[0]?.id || '' })
    setEditingId(null)
    setModalMode('add')
  }

  const openEdit = (d) => {
    setForm({
      driver_code: d.driver_code,
      name: d.name,
      phone: d.phone,
      vehicle_type: d.vehicle_type,
      vehicle_number: d.vehicle_number,
      status: d.status,
      current_zone_id: d.current_zone_id || '',
      rating: d.rating,
    })
    setEditingId(d.id)
    setModalMode('edit')
  }

  const handleSave = async (e) => {
    e.preventDefault()
    setError('')
    try {
      const payload = {
        ...form,
        current_zone_id: form.current_zone_id ? Number(form.current_zone_id) : null,
        rating: Number(form.rating),
      }
      if (modalMode === 'add') {
        await apiRequest('/api/drivers', {
          method: 'POST',
          body: JSON.stringify(payload),
        })
      } else {
        delete payload.driver_code
        await apiRequest(`/api/drivers/${editingId}`, {
          method: 'PUT',
          body: JSON.stringify(payload),
        })
      }
      setModalMode(null)
      await loadDrivers()
    } catch (err) {
      setError(err.message || 'Failed to save driver')
    }
  }

  const changeStatus = async (driverId, newStatus) => {
    try {
      await apiRequest(`/api/drivers/${driverId}/status`, {
        method: 'PATCH',
        body: JSON.stringify({ status: newStatus }),
      })
      await loadDrivers()
    } catch (err) {
      setError(err.message || 'Status update failed')
    }
  }

  const viewHistory = async (d) => {
    try {
      const rows = await apiRequest(`/api/drivers/${d.id}/history`)
      setHistoryModal({ driver: d, rows })
    } catch (err) {
      setError(err.message || 'Failed to load driver history')
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-slate-900">Driver Fleet Management</h1>
          <p className="text-sm text-slate-500 mt-0.5">
            Simulated Pune pilot drivers, availability controls, and allocation histories.
          </p>
        </div>
        <button
          onClick={openAdd}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-navy-900 hover:bg-navy-800 text-white text-sm font-semibold self-start"
        >
          <Plus className="w-4 h-4" />
          Add Driver
        </button>
      </div>

      {error && (
        <div className="p-3.5 rounded-xl bg-red-50 border border-red-200 text-sm text-red-700">
          {error}
        </div>
      )}

      <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
        {loading ? (
          <p className="text-sm text-slate-500">Loading fleet drivers...</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="border-b border-slate-200 text-slate-500 uppercase">
                <tr>
                  <th className="py-2.5 pr-3">Code</th>
                  <th className="py-2.5 pr-3">Driver</th>
                  <th className="py-2.5 pr-3">Vehicle</th>
                  <th className="py-2.5 pr-3">Current Zone</th>
                  <th className="py-2.5 pr-3">Status</th>
                  <th className="py-2.5 pr-3">Active Allocation</th>
                  <th className="py-2.5 pr-3">Rating</th>
                  <th className="py-2.5">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {drivers.map((d) => (
                  <tr key={d.id}>
                    <td className="py-3 pr-3 font-mono font-semibold text-slate-700">
                      {d.driver_code}
                    </td>
                    <td className="py-3 pr-3">
                      <p className="font-semibold text-slate-900">{d.name}</p>
                      <p className="text-slate-500">{d.phone}</p>
                    </td>
                    <td className="py-3 pr-3">
                      <p className="font-medium text-slate-800">{d.vehicle_type}</p>
                      <p className="text-slate-500">{d.vehicle_number}</p>
                    </td>
                    <td className="py-3 pr-3 text-slate-700">{d.current_zone_name || 'Unassigned'}</td>
                    <td className="py-3 pr-3">
                      <select
                        value={d.status}
                        onChange={(e) => changeStatus(d.id, e.target.value)}
                        className="px-2 py-1 text-xs border border-slate-300 rounded-md bg-white"
                      >
                        <option value="AVAILABLE">AVAILABLE</option>
                        <option value="BUSY">BUSY</option>
                        <option value="OFFLINE">OFFLINE</option>
                      </select>
                    </td>
                    <td className="py-3 pr-3">
                      {d.active_allocation_status ? (
                        <div className="space-y-0.5">
                          <StatusBadge value={d.active_allocation_status} />
                          <p className="text-[11px] text-slate-500">{d.active_allocation_zone}</p>
                        </div>
                      ) : (
                        <span className="text-slate-400">None</span>
                      )}
                    </td>
                    <td className="py-3 pr-3 font-semibold text-slate-800">{d.rating}</td>
                    <td className="py-3">
                      <div className="flex items-center gap-2">
                        <button
                          onClick={() => openEdit(d)}
                          className="p-1.5 rounded-md border border-slate-200 hover:bg-slate-100 text-slate-700"
                          title="Edit driver"
                        >
                          <Edit3 className="w-3.5 h-3.5" />
                        </button>
                        <button
                          onClick={() => viewHistory(d)}
                          className="p-1.5 rounded-md border border-slate-200 hover:bg-slate-100 text-slate-700"
                          title="Allocation history"
                        >
                          <History className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Add/Edit Modal */}
      {modalMode && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-xl max-w-md w-full p-6 shadow-xl">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-base font-bold text-slate-900">
                {modalMode === 'add' ? 'Add New Driver' : 'Edit Driver Details'}
              </h3>
              <button onClick={() => setModalMode(null)} className="text-slate-400 hover:text-slate-700">
                <X className="w-5 h-5" />
              </button>
            </div>
            <form onSubmit={handleSave} className="space-y-3 text-sm">
              {modalMode === 'add' && (
                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">Driver Code</label>
                  <input
                    required
                    value={form.driver_code}
                    onChange={(e) => setForm((f) => ({ ...f, driver_code: e.target.value }))}
                    placeholder="DRV-113"
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                  />
                </div>
              )}
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1">Full Name</label>
                <input
                  required
                  value={form.name}
                  onChange={(e) => setForm((f) => ({ ...f, name: e.target.value }))}
                  className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">Phone</label>
                  <input
                    required
                    value={form.phone}
                    onChange={(e) => setForm((f) => ({ ...f, phone: e.target.value }))}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                  />
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">Rating</label>
                  <input
                    type="number"
                    step="0.1"
                    min="1"
                    max="5"
                    value={form.rating}
                    onChange={(e) => setForm((f) => ({ ...f, rating: e.target.value }))}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                  />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">Vehicle Type</label>
                  <select
                    value={form.vehicle_type}
                    onChange={(e) => setForm((f) => ({ ...f, vehicle_type: e.target.value }))}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                  >
                    <option value="Go Sedan">Go Sedan</option>
                    <option value="Go Mini">Go Mini</option>
                    <option value="Premier Sedan">Premier Sedan</option>
                    <option value="Auto">Auto</option>
                    <option value="Uber XL">Uber XL</option>
                    <option value="Bike">Bike</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">Vehicle Number</label>
                  <input
                    required
                    value={form.vehicle_number}
                    onChange={(e) => setForm((f) => ({ ...f, vehicle_number: e.target.value }))}
                    placeholder="MH-12-PQ-4113"
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg"
                  />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">Zone</label>
                  <select
                    value={form.current_zone_id}
                    onChange={(e) => setForm((f) => ({ ...f, current_zone_id: e.target.value }))}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                  >
                    <option value="">Unassigned</option>
                    {zones.map((z) => (
                      <option key={z.id} value={z.id}>
                        {z.name}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1">Status</label>
                  <select
                    value={form.status}
                    onChange={(e) => setForm((f) => ({ ...f, status: e.target.value }))}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg bg-white"
                  >
                    <option value="AVAILABLE">AVAILABLE</option>
                    <option value="BUSY">BUSY</option>
                    <option value="OFFLINE">OFFLINE</option>
                  </select>
                </div>
              </div>
              <div className="flex justify-end gap-2 pt-3">
                <button
                  type="button"
                  onClick={() => setModalMode(null)}
                  className="px-4 py-2 rounded-lg border border-slate-300 text-xs font-semibold"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 rounded-lg bg-navy-900 text-white text-xs font-semibold"
                >
                  Save Driver
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* History Modal */}
      {historyModal && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <div className="bg-white rounded-xl max-w-lg w-full p-6 shadow-xl">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-base font-bold text-slate-900">
                Allocation History — {historyModal.driver.name} ({historyModal.driver.driver_code})
              </h3>
              <button onClick={() => setHistoryModal(null)} className="text-slate-400 hover:text-slate-700">
                <X className="w-5 h-5" />
              </button>
            </div>
            {historyModal.rows.length === 0 ? (
              <p className="text-xs text-slate-500">No allocation history for this driver yet.</p>
            ) : (
              <div className="space-y-2.5 max-h-80 overflow-y-auto">
                {historyModal.rows.map((h) => (
                  <div key={h.id} className="p-3 rounded-lg bg-slate-50 border border-slate-200 text-xs">
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-slate-900">{h.zone_name}</span>
                      <StatusBadge value={h.action} />
                    </div>
                    <p className="text-slate-600 mt-1">{h.notes}</p>
                    <p className="text-slate-400 mt-1">{new Date(h.created_at).toLocaleString()}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  )
}
