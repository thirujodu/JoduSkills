import { useEffect, useState } from 'react'
import { apiDownload } from '../services/api'

export default function MiniProjectThumbnail({ projectId, admin = false, draft = false, alt = '', className = '' }) {
  const [result, setResult] = useState(null)
  const enabled = Boolean(projectId)
  const requestKey = `${projectId}:${admin}:${draft}`

  useEffect(() => {
    let active = true
    let objectUrl = ''
    if (!enabled) return () => { active = false }

    const path = admin
      ? `/admin/cms/projects/${projectId}/thumbnail/${draft ? '?draft=1' : ''}`
      : `/projects/${projectId}/thumbnail/`
    apiDownload(path).then(({ blob }) => {
      if (!active) return
      objectUrl = URL.createObjectURL(blob)
      setResult({ requestKey, source: objectUrl, error: '' })
    }).catch((requestError) => {
      if (active) setResult({ requestKey, source: '', error: requestError.message || 'Thumbnail could not be loaded.' })
    })

    return () => {
      active = false
      if (objectUrl) URL.revokeObjectURL(objectUrl)
    }
  }, [admin, draft, enabled, projectId, requestKey])

  if (!enabled) return null
  const currentResult = result?.requestKey === requestKey ? result : null
  if (currentResult?.error) return <p className="project-thumbnail-error" role="alert">{currentResult.error}</p>
  return currentResult?.source ? <img className={className} src={currentResult.source} alt={alt} /> : <span className="project-thumbnail-loading" role="status">Loading thumbnail…</span>
}
