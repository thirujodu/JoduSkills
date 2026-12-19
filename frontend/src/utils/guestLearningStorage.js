const BOOKMARKS_KEY = 'joduskills-guest-bookmarks'
const RECENT_KEY = 'joduskills-guest-recent'
const PRACTICE_KEY = 'joduskills-guest-practice'

function readList(key) {
  try {
    const value = JSON.parse(window.localStorage.getItem(key) || '[]')
    return Array.isArray(value) ? value : []
  } catch {
    return []
  }
}

function writeList(key, value) {
  try {
    window.localStorage.setItem(key, JSON.stringify(value))
  } catch {
    // Guest storage can be unavailable in privacy-restricted browsers.
  }
}

export function getGuestBookmarks() {
  return readList(BOOKMARKS_KEY)
}

export function toggleGuestBookmark(topicId) {
  const id = String(topicId)
  const current = getGuestBookmarks()
  const next = current.includes(id)
    ? current.filter((item) => item !== id)
    : [...current, id]
  writeList(BOOKMARKS_KEY, next)
  return next.includes(id)
}

export function recordGuestTopicView(topic) {
  const entry = {
    courseSlug: topic.courseSlug,
    topicId: String(topic.topicId),
    title: topic.title,
    viewedAt: new Date().toISOString(),
  }
  const next = [
    entry,
    ...getGuestRecentTopics().filter((item) => item.topicId !== entry.topicId),
  ].slice(0, 20)
  writeList(RECENT_KEY, next)
}

export function getGuestRecentTopics() {
  return readList(RECENT_KEY)
}

export function recordGuestPracticeCompletion(result) {
  const entry = {
    assessmentId: String(result.assessmentId),
    topicId: String(result.topicId),
    isPassed: Boolean(result.isPassed),
    percentage: Number(result.percentage) || 0,
    completedAt: new Date().toISOString(),
  }
  const next = [
    entry,
    ...readList(PRACTICE_KEY).filter((item) => item.assessmentId !== entry.assessmentId),
  ].slice(0, 50)
  writeList(PRACTICE_KEY, next)
}

export function getGuestPracticeCompletions() {
  return readList(PRACTICE_KEY)
}
