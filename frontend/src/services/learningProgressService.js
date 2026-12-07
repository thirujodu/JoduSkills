export const DEMO_PROGRESS_STORAGE_KEY = 'joduskills.demo-python-progress.v1'

export function getOrderedTopics(modules) {
  return modules.flatMap((module) => module.topics)
}

function normalizeCompletedTopicSlugs(completedTopicSlugs, orderedTopics) {
  if (!Array.isArray(completedTopicSlugs)) return []

  const completed = new Set(
    completedTopicSlugs.filter((slug) => orderedTopics.some((topic) => topic.slug === slug)),
  )

  const orderedCompleted = []
  for (const topic of orderedTopics) {
    if (!completed.has(topic.slug)) break
    orderedCompleted.push(topic.slug)
  }
  return orderedCompleted
}

export function getTopicAccess(topicSlug, orderedTopics, completedTopicSlugs) {
  const completed = normalizeCompletedTopicSlugs(completedTopicSlugs, orderedTopics)
  const topicIndex = orderedTopics.findIndex((topic) => topic.slug === topicSlug)

  if (topicIndex < 0) {
    return { status: 'LOCKED', canAccess: false, requiredTopic: null }
  }
  if (topicIndex < completed.length) {
    return { status: 'COMPLETED', canAccess: true, requiredTopic: null }
  }
  if (topicIndex === completed.length) {
    return { status: 'AVAILABLE', canAccess: true, requiredTopic: null }
  }
  return {
    status: 'LOCKED',
    canAccess: false,
    requiredTopic: orderedTopics[completed.length] || null,
  }
}

export function getNextPrerequisite(topicSlug, orderedTopics, completedTopicSlugs) {
  return getTopicAccess(topicSlug, orderedTopics, completedTopicSlugs).requiredTopic
}

export function getTopicStatuses({
  orderedTopics,
  completedTopicSlugs,
  activeTopicSlug,
  activeTab,
  assessmentSessions,
  visitedTopicSlugs,
  assessmentTopicSlugs,
}) {
  const visited = new Set(visitedTopicSlugs)
  const assessmentTopics = new Set(assessmentTopicSlugs)

  return Object.fromEntries(orderedTopics.map((topic) => {
    const access = getTopicAccess(topic.slug, orderedTopics, completedTopicSlugs)
    if (access.status === 'LOCKED' || access.status === 'COMPLETED') {
      return [topic.slug, access.status]
    }

    const session = assessmentSessions[topic.slug]
    if (session?.result && !session.result.isPassed) {
      return [topic.slug, 'RETRY_REQUIRED']
    }
    if (assessmentTopics.has(topic.slug) && (
      topic.slug === activeTopicSlug && activeTab === 'quiz'
      || session?.attemptHistory?.length
    )) {
      return [topic.slug, 'ASSESSMENT_PENDING']
    }
    if (topic.slug === activeTopicSlug || visited.has(topic.slug)) {
      return [topic.slug, 'IN_PROGRESS']
    }
    return [topic.slug, 'AVAILABLE']
  }))
}

export function getModuleCompletion(module, completedTopicSlugs) {
  const completed = new Set(normalizeCompletedTopicSlugs(completedTopicSlugs, module.topics))
  const total = module.topics.length
  const completedCount = module.topics.filter((topic) => completed.has(topic.slug)).length

  return {
    completed: completedCount,
    total,
    percentage: total ? Math.round((completedCount / total) * 100) : 0,
  }
}

export function getOverallCompletion(modules, completedTopicSlugs) {
  const orderedTopics = getOrderedTopics(modules)
  const completed = normalizeCompletedTopicSlugs(completedTopicSlugs, orderedTopics)
  const total = orderedTopics.length

  return {
    completed: completed.length,
    total,
    percentage: total ? Math.round((completed.length / total) * 100) : 0,
  }
}

export function completeDemoTopic(topicSlug, orderedTopics, completedTopicSlugs) {
  const completed = normalizeCompletedTopicSlugs(completedTopicSlugs, orderedTopics)
  const access = getTopicAccess(topicSlug, orderedTopics, completed)

  if (access.status !== 'AVAILABLE') return completed
  return [...completed, topicSlug]
}

export function loadDemoProgress(orderedTopics) {
  if (typeof window === 'undefined') return []

  let serialized
  try {
    serialized = window.localStorage.getItem(DEMO_PROGRESS_STORAGE_KEY)
  } catch (error) {
    console.error('Unable to read local demo learning progress.', error)
    return []
  }
  if (!serialized) return []

  let progress
  try {
    progress = JSON.parse(serialized)
  } catch (error) {
    console.error('Stored demo learning progress is invalid JSON.', error)
    return []
  }
  if (!progress || !Array.isArray(progress.completedTopicSlugs)) {
    console.error('Stored demo learning progress has an invalid shape.')
    return []
  }

  return normalizeCompletedTopicSlugs(progress.completedTopicSlugs, orderedTopics)
}

export function saveDemoProgress(completedTopicSlugs, orderedTopics) {
  if (typeof window === 'undefined') return false

  const progress = {
    completedTopicSlugs: normalizeCompletedTopicSlugs(completedTopicSlugs, orderedTopics),
  }
  try {
    window.localStorage.setItem(DEMO_PROGRESS_STORAGE_KEY, JSON.stringify(progress))
    return true
  } catch (error) {
    console.error('Unable to save local demo learning progress.', error)
    return false
  }
}

export function resetDemoProgress() {
  if (typeof window === 'undefined') return false

  try {
    window.localStorage.removeItem(DEMO_PROGRESS_STORAGE_KEY)
    return true
  } catch (error) {
    console.error('Unable to reset local demo learning progress.', error)
    return false
  }
}
