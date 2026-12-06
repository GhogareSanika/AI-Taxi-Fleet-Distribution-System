import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from './hooks/useAuth'
import { DashboardLayout } from './layouts/DashboardLayout'
import { LoginPage } from './pages/LoginPage'
import { AdminDashboardPage } from './pages/AdminDashboardPage'
import { DemandPredictionPage } from './pages/DemandPredictionPage'
import { HotspotMapPage } from './pages/HotspotMapPage'
import { AllocationsPage } from './pages/AllocationsPage'
import { DriversPage } from './pages/DriversPage'
import { RidesPage } from './pages/RidesPage'
import { DriverDashboardPage } from './pages/DriverDashboardPage'

function ProtectedRoute({ allowedRole, children }) {
  const { user, loading } = useAuth()
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center text-sm text-slate-500">
        Verifying session...
      </div>
    )
  }
  if (!user) return <Navigate to="/login" replace />
  if (allowedRole && user.role !== allowedRole) {
    return <Navigate to={user.role === 'ADMIN' ? '/admin' : '/driver'} replace />
  }
  return children
}

function HomeRedirect() {
  const { user, loading } = useAuth()
  if (loading) return null
  if (!user) return <Navigate to="/login" replace />
  return <Navigate to={user.role === 'ADMIN' ? '/admin' : '/driver'} replace />
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<HomeRedirect />} />
          <Route path="/login" element={<LoginPage />} />

          <Route
            path="/admin"
            element={
              <ProtectedRoute allowedRole="ADMIN">
                <DashboardLayout />
              </ProtectedRoute>
            }
          >
            <Route index element={<AdminDashboardPage />} />
            <Route path="predictions" element={<DemandPredictionPage />} />
            <Route path="hotspots" element={<HotspotMapPage />} />
            <Route path="allocations" element={<AllocationsPage />} />
            <Route path="drivers" element={<DriversPage />} />
            <Route path="rides" element={<RidesPage />} />
          </Route>

          <Route
            path="/driver"
            element={
              <ProtectedRoute allowedRole="DRIVER">
                <DashboardLayout />
              </ProtectedRoute>
            }
          >
            <Route index element={<DriverDashboardPage />} />
          </Route>

          <Route path="*" element={<HomeRedirect />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  )
}
