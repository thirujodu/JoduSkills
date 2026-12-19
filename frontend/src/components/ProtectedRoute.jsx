import { Navigate, useLocation } from 'react-router-dom'
import useAuth from '../hooks/useAuth'
import { dashboardPathForRole } from '../utils/roleNavigation'

function loginPathForRoles(roles) {
  if (roles.includes('MENTOR')) return '/mentor-login'
  if (roles.some((role) => ['ADMIN', 'CONTENT_MANAGER'].includes(role))) return '/admin-login'
  return '/login'
}

export default function ProtectedRoute({ children, allowedRoles }) {
  const { user, loading } = useAuth()
  const location = useLocation()
  if (loading) return <section className="route-loading" role="status">Loading account…</section>
  if (!user) return <Navigate to={loginPathForRoles(allowedRoles || [])} replace state={{ from: `${location.pathname}${location.search}` }} />
  if (allowedRoles && !allowedRoles.includes(user.role)) {
    return <Navigate to={dashboardPathForRole(user.role)} replace />
  }
  return children
}
