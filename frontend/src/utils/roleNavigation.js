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
