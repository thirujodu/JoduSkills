import { useCallback, useEffect, useMemo, useState } from 'react'
import { authService, clearAccessToken, setAccessToken } from '../services/api'
import { AuthContext } from './authContext'

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)

  const logout = useCallback(async () => {
    try {
      await authService.logout()
    } finally {
      clearAccessToken()
      setUser(null)
    }
  }, [])

  useEffect(() => {
    let active = true
    authService.refresh().then((data) => {
      if (!data?.access) return null
      setAccessToken(data.access)
      return authService.me()
    }).then((profile) => profile && active && setUser(profile)).catch(() => {
      clearAccessToken()
      if (active) setUser(null)
    }).finally(() => active && setLoading(false))
    return () => { active = false }
  }, [])

  const login = useCallback(async (credentials, portal = 'student') => {
    const data = portal === 'student'
      ? await authService.login(credentials)
      : await authService.portalLogin(portal, credentials)
    setAccessToken(data.access)
    const profile = await authService.me()
    setUser(profile)
    return profile
  }, [])

  const register = useCallback(async (payload) => {
    const data = await authService.register(payload)
    setAccessToken(data.access)
    setUser(data.user)
    return data.user
  }, [])

  const value = useMemo(() => ({ user, loading, login, register, logout, refreshUser: () => authService.me().then(setUser) }), [user, loading, login, register, logout])
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
