const DEFAULT_API_BASE_URL = import.meta.env.PROD ? '/api/v1' : 'http://127.0.0.1:8000/api/v1'
const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || DEFAULT_API_BASE_URL).replace(/\/$/, '')
let accessToken = null
let refreshPromise = null
let csrfToken = null

async function fetchApi(url, options) {
  try {
    return await fetch(url, options)
  } catch (error) {
    if (error?.name === 'AbortError') throw error
    throw new Error('Unable to reach the server. Please check your connection and try again.')
  }
}

export function setAccessToken(token) {
  accessToken = token
}

export function clearAccessToken() {
  accessToken = null
}

async function getCsrfToken() {
  if (csrfToken) return csrfToken
  const response = await fetchApi(`${API_BASE_URL}/auth/csrf/`, { credentials: 'include' })
  if (!response.ok) throw new Error('Unable to verify this session. Please try again.')
  const data = await response.json()
  if (!data.csrfToken) throw new Error('Unable to verify this session. Please try again.')
  csrfToken = data.csrfToken
  return csrfToken
}

async function refreshAccessToken() {
  if (refreshPromise) return refreshPromise
  refreshPromise = (async () => {
    const csrf = await getCsrfToken()
    const response = await fetch(`${API_BASE_URL}/auth/refresh/`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrf },
      credentials: 'include',
      body: '{}',
    })
    if (!response.ok) throw new Error('Session expired')
    const data = await response.json()
    accessToken = data.access
    return accessToken
  })()
  try {
    return await refreshPromise
  } finally {
    refreshPromise = null
  }
}

export async function apiRequest(path, options = {}) {
  const send = async (token) => {
    const headers = new Headers(options.headers || {})
    const isFormData = typeof FormData !== 'undefined' && options.body instanceof FormData
    if (options.body && !isFormData && !headers.has('Content-Type')) headers.set('Content-Type', 'application/json')
    if (path === '/auth/refresh/' || path === '/auth/logout/') {
      headers.set('X-CSRFToken', await getCsrfToken())
    }
    if (token) headers.set('Authorization', `Bearer ${token}`)
    return fetchApi(`${API_BASE_URL}${path}`, { ...options, headers, credentials: 'include' })
  }

  let response = await send(accessToken)
  if (response.status === 401 && accessToken) {
    try {
      response = await send(await refreshAccessToken())
    } catch {
      clearAccessToken()
    }
  }
  if (response.status === 204) return null
  const data = await response.json().catch(() => null)
  if (!response.ok) {
    const error = new Error(data?.detail || data?.message || `Request failed (${response.status})`)
    error.status = response.status
    error.data = data
    throw error
  }
  return data
}

export async function apiDownload(path) {
  const send = (token) => fetchApi(`${API_BASE_URL}${path}`, {
    credentials: 'include',
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  })
  let response = await send(accessToken)
  if (response.status === 401) {
    try {
      response = await send(await refreshAccessToken())
    } catch (refreshError) {
      clearAccessToken()
      throw refreshError
    }
  }
  if (!response.ok) {
    const data = await response.json().catch(() => null)
    const error = new Error(data?.detail || data?.message || `Download failed (${response.status})`)
    error.status = response.status
    error.data = data
    throw error
  }
  const disposition = response.headers.get('Content-Disposition') || ''
  const filenameMatch = disposition.match(/filename\*=UTF-8''([^;]+)|filename="?([^";]+)"?/i)
  const filename = filenameMatch ? decodeURIComponent(filenameMatch[1] || filenameMatch[2]) : ''
  return { blob: await response.blob(), filename }
}

export const authService = {
  register: (profile) => apiRequest('/auth/register/', { method: 'POST', body: JSON.stringify(profile) }),
  login: (credentials) => apiRequest('/auth/login/', { method: 'POST', body: JSON.stringify(credentials) }),
  logout: () => apiRequest('/auth/logout/', { method: 'POST', body: '{}' }),
  refresh: () => apiRequest('/auth/refresh/', { method: 'POST', body: '{}' }),
  me: () => apiRequest('/auth/me/'),
  profile: () => apiRequest('/auth/profile/'),
  updateProfile: (profile) => apiRequest('/auth/profile/', { method: 'PATCH', body: JSON.stringify(profile) }),
  changePassword: (passwords) => apiRequest('/auth/change-password/', { method: 'POST', body: JSON.stringify(passwords) }),
  requestPasswordReset: (email) => apiRequest('/auth/password-reset/', {
    method: 'POST',
    body: JSON.stringify({ email }),
  }),
  confirmPasswordReset: (payload) => apiRequest('/auth/password-reset/confirm/', {
    method: 'POST',
    body: JSON.stringify(payload),
  }),
}

export const adminService = {
  dashboard: () => apiRequest('/admin/dashboard/'),
}

export const courseService = {
  categories: () => apiRequest('/categories/'),
  list: (params = {}) => {
    const query = new URLSearchParams(params)
    return apiRequest(`/courses/${query.toString() ? `?${query}` : ''}`)
  },
  get: (slug) => apiRequest(`/courses/${encodeURIComponent(slug)}/`),
  curriculum: (slug) => apiRequest(`/courses/${encodeURIComponent(slug)}/curriculum/`),
  projects: (slug) => apiRequest(`/courses/${encodeURIComponent(slug)}/projects/`),
  interviews: (slug, params = {}) => {
    const query = new URLSearchParams(params)
    return apiRequest(`/courses/${encodeURIComponent(slug)}/interview-questions/${query.toString() ? `?${query}` : ''}`)
  },
}

export const learningService = {
  enroll: (courseSlug) => apiRequest('/enrollments/', { method: 'POST', body: JSON.stringify({ course_slug: courseSlug }) }),
  dashboard: () => apiRequest('/me/dashboard/'),
  enrollments: () => apiRequest('/me/enrollments/'),
  progress: (courseSlug) => apiRequest(`/me/courses/${encodeURIComponent(courseSlug)}/progress/`),
  continueLearning: () => apiRequest('/me/continue-learning/'),
  startTopic: (topicId) => apiRequest(`/topics/${topicId}/start/`, { method: 'POST' }),
  topic: (topicId) => apiRequest(`/topics/${topicId}/`),
  content: (topicId) => apiRequest(`/topics/${topicId}/content/`),
  examples: (topicId) => apiRequest(`/topics/${topicId}/examples/`),
  interviews: (topicId) => apiRequest(`/topics/${topicId}/interview-questions/`),
  exercises: (topicId) => apiRequest(`/topics/${topicId}/exercises/`),
  materials: (topicId) => apiRequest(`/topics/${topicId}/materials/`),
  downloadMaterial: (materialId) => apiDownload(`/materials/${materialId}/download/`),
  assessments: (topicId) => apiRequest(`/topics/${topicId}/assessments/`),
  bookmarks: () => apiRequest('/me/bookmarks/'),
  addBookmark: (topicId) => apiRequest('/me/bookmarks/', { method: 'POST', body: JSON.stringify({ topic_id: topicId }) }),
  removeBookmark: (bookmarkId) => apiRequest(`/me/bookmarks/${bookmarkId}/`, { method: 'DELETE' }),
}

export const assessmentService = {
  start: (assessmentId) => apiRequest(`/assessments/${assessmentId}/start/`, { method: 'POST', body: '{}' }),
  getAttempt: (attemptId) => apiRequest(`/assessment-attempts/${attemptId}/`),
  submit: (attemptId, answers) => apiRequest(`/assessment-attempts/${attemptId}/submit/`, { method: 'POST', body: JSON.stringify({ answers }) }),
  result: (attemptId) => apiRequest(`/assessment-attempts/${attemptId}/result/`),
  history: () => apiRequest('/me/assessment-attempts/'),
}

export const internshipService = {
  programs: () => apiRequest('/internships/programs/'),
  program: (slug, plan, options = {}) => apiRequest(
    `/internships/programs/${encodeURIComponent(slug)}/${plan ? `?plan=${encodeURIComponent(plan)}` : ''}`,
    options,
  ),
  eligibility: (program, plan) => apiRequest(`/internships/eligibility/?program=${encodeURIComponent(program)}&plan=${encodeURIComponent(plan)}`),
  enroll: (programSlug, planSlug) => apiRequest('/internships/enrollments/', {
    method: 'POST',
    body: JSON.stringify({ program_slug: programSlug, plan_slug: planSlug }),
  }),
  enrollments: () => apiRequest('/internships/me/enrollments/'),
  enrollment: (id) => apiRequest(`/internships/me/enrollments/${id}/`),
  createPaymentOrder: (id) => apiRequest(`/internships/me/enrollments/${id}/payment-order/`, {
    method: 'POST',
    body: '{}',
  }),
  verifyPayment: (payment) => apiRequest('/internships/payments/verify/', {
    method: 'POST',
    body: JSON.stringify(payment),
  }),
  failPayment: (payment) => apiRequest('/internships/payments/failure/', {
    method: 'POST',
    body: JSON.stringify(payment),
  }),
  cancelPayment: (paymentId) => apiRequest('/internships/payments/cancel/', {
    method: 'POST',
    body: JSON.stringify({ payment_id: paymentId }),
  }),
  verifyCertificate: (token) => apiRequest(`/certificates/verify/${encodeURIComponent(token)}/`),
  downloadCertificate: (id) => apiDownload(`/certificates/me/${id}/download/`),
  submitAssignment: (enrollmentId, assignmentId, formData) => apiRequest(
    `/internships/me/enrollments/${enrollmentId}/assignments/${assignmentId}/submissions/`,
    { method: 'POST', body: formData },
  ),
  submitProject: (enrollmentId, projectId, formData) => apiRequest(
    `/internships/me/enrollments/${enrollmentId}/projects/${projectId}/submissions/`,
    { method: 'POST', body: formData },
  ),
  mentorDashboard: () => apiRequest('/internships/mentor/dashboard/'),
  evaluate: (kind, submissionId, evaluation) => apiRequest(
    `/internships/mentor/${encodeURIComponent(kind)}/${submissionId}/evaluate/`,
    { method: 'POST', body: JSON.stringify(evaluation) },
  ),
  recommendCompletion: (enrollmentId, finalFeedback) => apiRequest(
    `/internships/mentor/enrollments/${enrollmentId}/completion/`,
    { method: 'POST', body: JSON.stringify({ final_feedback: finalFeedback }) },
  ),
  downloadSubmission: (kind, submissionId) => apiDownload(
    `/internships/submissions/${encodeURIComponent(kind)}/${submissionId}/download/`,
  ),
}
