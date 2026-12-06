import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Car, Lock, Mail, ShieldCheck, UserCheck } from 'lucide-react'
import { useAuth } from '../hooks/useAuth'

export function LoginPage() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setSubmitting(true)
    try {
      const loggedInUser = await login(email, password)
      navigate(loggedInUser.role === 'ADMIN' ? '/admin' : '/driver', { replace: true })
    } catch (err) {
      setError(err.message || 'Login failed')
    } finally {
      setSubmitting(false)
    }
  }

  const fillDemo = (demoEmail, demoPass) => {
    setEmail(demoEmail)
    setPassword(demoPass)
    setError('')
  }

  return (
    <div className="min-h-screen bg-navy-950 flex items-center justify-center p-4">
      <div className="w-full max-w-4xl grid grid-cols-1 lg:grid-cols-2 bg-white rounded-2xl shadow-2xl overflow-hidden border border-slate-800">
        {/* Left Navy Branding Panel */}
        <div className="bg-navy-900 text-white p-8 sm:p-10 flex flex-col justify-between">
          <div>
            <div className="flex items-center gap-3 mb-8">
              <div className="w-11 h-11 rounded-xl bg-blue-600 flex items-center justify-center shadow-lg">
                <Car className="w-6 h-6 text-white" />
              </div>
              <div>
                <h1 className="text-xl font-bold tracking-tight">FleetPulse AI</h1>
                <p className="text-xs text-slate-400">Demand Prediction & Fleet Dispatch</p>
              </div>
            </div>

            <h2 className="text-2xl font-bold leading-snug mb-4">
              AI Taxi Fleet Management & Demand Prediction System
            </h2>
            <p className="text-sm text-slate-300 leading-relaxed">
              Integrated Random Forest demand forecasting (trained on 160,609 historical NCR rides),
              interactive Pune pilot hotspot mapping, and real-time driver allocation workflow.
            </p>
          </div>

          <div className="mt-8 pt-6 border-t border-slate-800 space-y-3">
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
              Development Demo Credentials
            </p>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
              <button
                type="button"
                onClick={() => fillDemo('admin@taxifleet.com', 'admin123')}
                className="text-left p-3 rounded-lg bg-navy-800 hover:bg-navy-700 border border-slate-700 transition-colors"
              >
                <div className="flex items-center gap-1.5 text-xs font-semibold text-blue-300">
                  <ShieldCheck className="w-3.5 h-3.5" />
                  Admin Demo
                </div>
                <p className="text-xs text-slate-300 mt-1">admin@taxifleet.com</p>
                <p className="text-[11px] text-slate-400">Pass: admin123</p>
              </button>

              <button
                type="button"
                onClick={() => fillDemo('driver@taxifleet.com', 'driver123')}
                className="text-left p-3 rounded-lg bg-navy-800 hover:bg-navy-700 border border-slate-700 transition-colors"
              >
                <div className="flex items-center gap-1.5 text-xs font-semibold text-emerald-300">
                  <UserCheck className="w-3.5 h-3.5" />
                  Driver Demo
                </div>
                <p className="text-xs text-slate-300 mt-1">driver@taxifleet.com</p>
                <p className="text-[11px] text-slate-400">Pass: driver123</p>
              </button>
            </div>
          </div>
        </div>

        {/* Right Sign-in Form */}
        <div className="p-8 sm:p-10 flex flex-col justify-center">
          <div className="mb-6">
            <h3 className="text-xl font-bold text-slate-900">Sign in to your workspace</h3>
            <p className="text-sm text-slate-500 mt-1">
              Enter your fleet administrator or driver credentials below.
            </p>
          </div>

          {error && (
            <div className="mb-4 p-3 rounded-lg bg-red-50 border border-red-200 text-sm text-red-700">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1.5">
                Email Address
              </label>
              <div className="relative">
                <Mail className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="admin@taxifleet.com"
                  className="w-full pl-10 pr-3.5 py-2.5 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-navy-700"
                />
              </div>
            </div>

            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1.5">
                Password
              </label>
              <div className="relative">
                <Lock className="w-4 h-4 text-slate-400 absolute left-3.5 top-3" />
                <input
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="w-full pl-10 pr-3.5 py-2.5 text-sm border border-slate-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-navy-700"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="w-full py-2.5 px-4 rounded-lg bg-navy-900 hover:bg-navy-800 text-white text-sm font-semibold transition-colors disabled:opacity-60"
            >
              {submitting ? 'Signing in...' : 'Sign In'}
            </button>
          </form>
        </div>
      </div>
    </div>
  )
}
