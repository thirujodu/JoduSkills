const LOCAL_API_HOST = typeof window !== 'undefined' && window.location.hostname === 'localhost'
  ? 'localhost'
  : '127.0.0.1'
const DEFAULT_API_BASE_URL = import.meta.env.PROD ? '/api/v1' : `http://${LOCAL_API_HOST}:8000/api/v1`
const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || DEFAULT_API_BASE_URL).replace(/\/$/, '')
let accessToken = null
let refreshPromise = null
let csrfToken = null
let csrfPromise = null

const FILE_FIELDS = new Set(['thumbnail', 'image', 'file', 'starter_file'])

function toFormData(payload) {
  const formData = new FormData()
  Object.entries(payload).forEach(([key, value]) => {
    if (value === undefined || value === null) return
    if (FILE_FIELDS.has(key) && !(value instanceof File)) return
    if (value instanceof File) formData.append(key, value)
    else if (typeof value === 'object') formData.append(key, JSON.stringify(value))
    else formData.append(key, String(value))
  })
  return formData
}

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

function clearCsrfToken() {
  csrfToken = null
  if (typeof document !== 'undefined') {
    document.cookie = 'csrftoken=; Max-Age=0; Path=/'
  }
}

async function getCsrfToken() {
  if (csrfToken) return csrfToken
  if (csrfPromise) return csrfPromise
  csrfPromise = (async () => {
    const response = await fetchApi(`${API_BASE_URL}/auth/csrf/`, { credentials: 'include' })
    if (!response.ok) throw new Error('Unable to verify this session. Please try again.')
    const data = await response.json()
    if (!data.csrfToken) throw new Error('Unable to verify this session. Please try again.')
    csrfToken = data.csrfToken
    return csrfToken
  })()
  try {
    return await csrfPromise
  } finally {
    csrfPromise = null
  }
}

async function requestRefresh(options) {
  const send = async () => {
    const headers = new Headers(options.headers || {})
    const isFormData = typeof FormData !== 'undefined' && options.body instanceof FormData
    if (options.body && !isFormData && !headers.has('Content-Type')) headers.set('Content-Type', 'application/json')
    headers.set('X-CSRFToken', await getCsrfToken())
    return fetchApi(`${API_BASE_URL}/auth/refresh/`, {
      ...options,
      method: options.method || 'POST',
      headers,
      credentials: 'include',
    })
  }

  let response = await send()
  if (response.status === 403) {
    clearCsrfToken()
    response = await send()
  }
  return response
}

async function refreshAccessToken() {
  if (refreshPromise) return refreshPromise
  refreshPromise = (async () => {
    const response = await requestRefresh({
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: '{}',
    })
    if (!response.ok || response.status === 204) throw new Error('Session expired')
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
  if (path === '/auth/refresh/') return { access: await refreshAccessToken() }

  const send = async (token) => {
    const headers = new Headers(options.headers || {})
    const isFormData = typeof FormData !== 'undefined' && options.body instanceof FormData
    if (options.body && !isFormData && !headers.has('Content-Type')) headers.set('Content-Type', 'application/json')
    if (path === '/auth/logout/') headers.set('X-CSRFToken', await getCsrfToken())
    if (token) headers.set('Authorization', `Bearer ${token}`)
    return fetchApi(`${API_BASE_URL}${path}`, { ...options, headers, credentials: 'include' })
  }

  let response = await send(accessToken)
  if (response.status === 401 && accessToken && path !== '/auth/refresh/') {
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
  portalLogin: (portal, credentials) => apiRequest(`/auth/${portal}/login/`, {
    method: 'POST',
    body: JSON.stringify(credentials),
  }),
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
  students: (search = '') => apiRequest(`/admin/students/${search ? `?search=${encodeURIComponent(search)}` : ''}`),
  updateStudent: (id, payload) => apiRequest(`/admin/students/${id}/`, { method: 'PATCH', body: JSON.stringify(payload) }),
  internships: () => apiRequest('/admin/internships/'),
  enrollments: () => apiRequest('/admin/enrollments/'),
  payments: () => apiRequest('/admin/payments/'),
  mentors: () => apiRequest('/admin/mentors/'),
  certificates: () => apiRequest('/admin/certificates/'),
  audit: () => apiRequest('/admin/audit/'),
  cms: {
    list: (resource, params = {}) => {
      const query = new URLSearchParams(params)
      return apiRequest(`/admin/cms/${resource}/${query.toString() ? `?${query}` : ''}`)
    },
    listAll: async (resource, params = {}) => {
      const query = new URLSearchParams(params)
      const items = []
      let page = 1
      while (true) {
        query.set('page', String(page))
        const data = await apiRequest(`/admin/cms/${resource}/?${query}`)
        if (!Array.isArray(data?.results)) throw new Error(`Could not load all pages for ${resource}.`)
        items.push(...data.results)
        if (!data.next) return items
        const baseUrl = API_BASE_URL.startsWith('/') ? window.location.origin : API_BASE_URL
        const nextPage = Number(new URL(data.next, baseUrl).searchParams.get('page'))
        if (!Number.isInteger(nextPage) || nextPage <= page) {
          throw new Error(`The ${resource} pagination response is invalid.`)
        }
        page = nextPage
      }
    },
    detail: (resource, id) => apiRequest(`/admin/cms/${resource}/${id}/`),
    create: (resource, payload) => {
      const hasFile = Object.values(payload).some((value) => value instanceof File)
      const body = hasFile ? toFormData(payload) : JSON.stringify(payload)
      return apiRequest(`/admin/cms/${resource}/`, { method: 'POST', body })
    },
    update: (resource, id, payload) => {
      const hasFile = Object.values(payload).some((value) => value instanceof File)
      const body = hasFile ? toFormData(payload) : JSON.stringify(payload)
      return apiRequest(`/admin/cms/${resource}/${id}/`, { method: 'PATCH', body })
    },
    delete: (resource, id, payload) => apiRequest(`/admin/cms/${resource}/${id}/`, {
      method: 'DELETE',
      ...(payload ? { body: JSON.stringify(payload) } : {}),
    }),
    action: (resource, id, action) => apiRequest(`/admin/cms/${resource}/${id}/${action}/`, { method: 'POST', body: '{}' }),
    publishCourse: (id, topicIds) => apiRequest(`/admin/cms/courses/${id}/publish/`, {
      method: 'POST',
      body: JSON.stringify({ topic_ids: topicIds }),
    }),
    validateCourse: (id, topicIds) => apiRequest(`/admin/cms/courses/${id}/validate/`, {
      method: 'POST',
      body: JSON.stringify(topicIds ? { topic_ids: topicIds } : {}),
    }),
    courseDeletionPreview: (id) => apiRequest(`/admin/cms/courses/${id}/delete-preview/`),
    reorder: (kind, parentId, ids, parentType) => apiRequest(`/admin/cms/reorder/${kind}/`, {
      method: 'POST',
      body: JSON.stringify({ parent_id: parentId, ids, ...(parentType ? { parent_type: parentType } : {}) }),
    }),
    createModules: (courseId, titles) => apiRequest(`/admin/cms/courses/${courseId}/modules/bulk/`, {
      method: 'POST',
      body: JSON.stringify({ titles }),
    }),
    createCourseTopic: (courseId, payload) => apiRequest(
      `/admin/cms/courses/${courseId}/topics/`,
      { method: 'POST', body: JSON.stringify(payload) },
    ),
    courseTopics: (courseId) => apiRequest(`/admin/cms/courses/${courseId}/topics/`),
    createTopics: (courseId, moduleOrTitles, titles) => {
      const byCourse = Array.isArray(moduleOrTitles)
      const url = byCourse
        ? `/admin/cms/courses/${courseId}/topics/bulk/`
        : `/admin/cms/courses/${courseId}/modules/${moduleOrTitles}/topics/bulk/`
      return apiRequest(url, { method: 'POST', body: JSON.stringify({ titles: byCourse ? moduleOrTitles : titles }) })
    },
    previewTopics: (courseId, moduleOrTitles, titles) => {
      const byCourse = Array.isArray(moduleOrTitles)
      const url = byCourse
        ? `/admin/cms/courses/${courseId}/topics/bulk/preview/`
        : `/admin/cms/courses/${courseId}/modules/${moduleOrTitles}/topics/bulk/preview/`
      return apiRequest(url, { method: 'POST', body: JSON.stringify({ titles: byCourse ? moduleOrTitles : titles }) })
    },
    importModule: (courseId, file) => {
      const formData = new FormData()
      formData.append('file', file)
      return apiRequest(`/admin/cms/courses/${courseId}/modules/import/`, { method: 'POST', body: formData })
    },
    previewModuleImport: (courseId, file) => {
      const formData = new FormData()
      formData.append('file', file)
      return apiRequest(`/admin/cms/courses/${courseId}/modules/import/preview/`, { method: 'POST', body: formData })
    },
    exportModule: async (courseId, moduleId) => {
      const result = await apiDownload(`/admin/cms/courses/${courseId}/modules/${moduleId}/export/`)
      const url = URL.createObjectURL(result.blob)
      const anchor = document.createElement('a')
      anchor.href = url
      anchor.download = result.filename || `module-${moduleId}.json`
      anchor.click()
      window.setTimeout(() => URL.revokeObjectURL(url), 1000)
    },
    importTopicContent: (courseId, moduleId, topicId, payload) => apiRequest(
      `/admin/cms/courses/${courseId}/modules/${moduleId}/topics/${topicId}/import/`,
      { method: 'POST', body: JSON.stringify(payload) },
    ),
    previewTopicContentImport: (courseId, moduleId, topicId, payload) => apiRequest(
      `/admin/cms/courses/${courseId}/modules/${moduleId}/topics/${topicId}/import/preview/`,
      { method: 'POST', body: JSON.stringify(payload) },
    ),
    importTopicContentFile: (courseId, moduleId, topicId, file) => {
      const formData = new FormData()
      formData.append('file', file)
      return apiRequest(`/admin/cms/courses/${courseId}/modules/${moduleId}/topics/${topicId}/import/`, { method: 'POST', body: formData })
    },
    previewTopicEditor: (courseId, moduleId, topicId, payload) => apiRequest(
      `/admin/cms/courses/${courseId}/modules/${moduleId}/topics/${topicId}/editor/preview/`,
      { method: 'POST', body: payload },
    ),
    saveTopicEditor: (courseId, moduleId, topicId, body) => apiRequest(
      `/admin/cms/courses/${courseId}/modules/${moduleId}/topics/${topicId}/editor/save/`,
      { method: 'POST', body },
    ),
    publishTopicEditor: (courseId, moduleId, topicId, reviewed) => apiRequest(
      `/admin/cms/courses/${courseId}/modules/${moduleId}/topics/${topicId}/editor/publish/`,
      { method: 'POST', body: JSON.stringify({ reviewed }) },
    ),
    previewTopicContentFile: (courseId, moduleId, topicId, file) => {
      const formData = new FormData()
      formData.append('file', file)
      return apiRequest(`/admin/cms/courses/${courseId}/modules/${moduleId}/topics/${topicId}/import/preview/`, { method: 'POST', body: formData })
    },
    importCourse: (file) => {
      const formData = new FormData()
      formData.append('file', file)
      return apiRequest('/admin/cms/courses/import/', { method: 'POST', body: formData })
    },
    previewImportCourse: (file) => {
      const formData = new FormData()
      formData.append('file', file)
      return apiRequest('/admin/cms/courses/import/preview/', { method: 'POST', body: formData })
    },
    previewCourse: (id) => apiRequest(`/admin/cms/courses/${id}/preview/`),
    exportCourse: async (id) => {
      const result = await apiDownload(`/admin/cms/courses/${id}/export/`)
      const url = URL.createObjectURL(result.blob)
      const anchor = document.createElement('a')
      anchor.href = url
      anchor.download = result.filename || `course-${id}.json`
      anchor.click()
      window.setTimeout(() => URL.revokeObjectURL(url), 1000)
    },
  },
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
  project: (projectId) => apiRequest(`/projects/${projectId}/`),
  interviews: (slug, params = {}) => {
    const query = new URLSearchParams(params)
    return apiRequest(`/courses/${encodeURIComponent(slug)}/interview-questions/${query.toString() ? `?${query}` : ''}`)
  },
}

export const miniProjectService = {
  list: (params = {}) => {
    const query = new URLSearchParams(params)
    return apiRequest(`/projects/${query.toString() ? `?${query}` : ''}`)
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
  guestStart: (assessmentId) => apiRequest(`/guest/assessments/${assessmentId}/start/`, { method: 'POST', body: '{}' }),
  guestSubmit: (attemptToken, answers) => apiRequest(`/guest/assessment-attempts/${encodeURIComponent(attemptToken)}/submit/`, {
    method: 'POST',
    body: JSON.stringify({ answers }),
  }),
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
