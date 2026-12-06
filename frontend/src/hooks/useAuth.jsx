import { createContext, useContext, useEffect, useState } from 'react'
import {
  apiRequest,
  clearStoredSession,
  getStoredToken,
  getStoredUser,
  setStoredSession,
} from '../services/api'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => getStoredUser())
  const [loading, setLoading] = useState(Boolean(getStoredToken()))

  useEffect(() => {
    const token = getStoredToken()
    if (!token) {
      setLoading(false)
      return
    }
    apiRequest('/api/auth/me')
      .then((me) => {
        setUser(me)
        setStoredSession(token, me)
      })
      .catch(() => {
        clearStoredSession()
        setUser(null)
      })
      .finally(() => setLoading(false))
  }, [])

  const login = async (email, password) => {
    const data = await apiRequest('/api/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    })
    setStoredSession(data.access_token, data.user)
    setUser(data.user)
    return data.user
  }

  const logout = async () => {
    try {
      await apiRequest('/api/auth/logout', { method: 'POST' })
    } catch {
      // Ignore network errors during logout cleanup
    } finally {
      clearStoredSession()
      setUser(null)
    }
  }

  return (
    <AuthContext.Provider value={{ user, loading, login, logout }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider')
  return ctx
}
