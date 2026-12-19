export function dashboardPathForRole(role) {
  switch (role) {
    case 'STUDENT':
      return '/dashboard'
    case 'MENTOR':
      return '/mentor/internships'
    case 'ADMIN':
    case 'CONTENT_MANAGER':
      return '/admin-dashboard'
    default:
      return '/'
  }
}

export function loginPathForRole(role) {
  switch (role) {
    case 'MENTOR':
      return '/mentor-login'
    case 'ADMIN':
    case 'CONTENT_MANAGER':
      return '/admin-login'
    default:
      return '/login'
  }
}

export function safeDashboardDestination(role, destination) {
  if (typeof destination !== 'string' || !destination.startsWith('/') || destination.startsWith('//')) return ''
  if (role === 'ADMIN' || role === 'CONTENT_MANAGER') {
    return destination === '/admin-dashboard' || destination.startsWith('/admin-dashboard/') || destination.startsWith('/admin-preview/') ? destination : ''
  }
  if (role === 'MENTOR') {
    return destination === '/mentor/internships' || destination.startsWith('/mentor/internships/') ? destination : ''
  }
  if (role === 'STUDENT') {
    return destination.startsWith('/admin-dashboard') || destination.startsWith('/admin-preview') || destination.startsWith('/mentor/') ? '' : destination
  }
  return ''
}
