import { useEffect, useRef, useState, useSyncExternalStore } from 'react'
import SplashBrandScene from './SplashScenes'
import './SplashScreen.css'

const INTRO_EXIT_START_MS = 5500
const EXIT_ANIMATION_MS = 500
const REDUCED_MOTION_QUERY = '(prefers-reduced-motion: reduce)'

function subscribeToReducedMotion(onChange) {
  const preference = window.matchMedia(REDUCED_MOTION_QUERY)
  preference.addEventListener('change', onChange)
  return () => preference.removeEventListener('change', onChange)
}

function getReducedMotionSnapshot() {
  return window.matchMedia(REDUCED_MOTION_QUERY).matches
}

function usePrefersReducedMotion() {
  return useSyncExternalStore(subscribeToReducedMotion, getReducedMotionSnapshot, () => false)
}

export default function SplashScreen({ appReady, onExitComplete }) {
  const prefersReducedMotion = usePrefersReducedMotion()
  const timelineStartedAt = useRef(null)
  const [timelineComplete, setTimelineComplete] = useState(false)
  const introComplete = timelineComplete || prefersReducedMotion
  const exiting = introComplete && appReady
  const settled = introComplete

  useEffect(() => {
    if (timelineStartedAt.current === null) timelineStartedAt.current = performance.now()
    if (timelineComplete || prefersReducedMotion) return undefined

    const elapsed = performance.now() - timelineStartedAt.current
    const remaining = Math.max(0, INTRO_EXIT_START_MS - elapsed)
    const timer = window.setTimeout(() => setTimelineComplete(true), remaining)
    return () => window.clearTimeout(timer)
  }, [prefersReducedMotion, timelineComplete])

  useEffect(() => {
    if (!exiting) return undefined

    const timer = window.setTimeout(
      onExitComplete,
      prefersReducedMotion ? 0 : EXIT_ANIMATION_MS,
    )
    return () => window.clearTimeout(timer)
  }, [exiting, onExitComplete, prefersReducedMotion])

  return (
    <div
      className={`splash-screen${exiting ? ' splash-screen--exiting' : ''}${settled ? ' splash-screen--settled' : ''}`}
      role="status"
      aria-label="Loading JoduSkills"
      aria-busy={!appReady}
    >
      <SplashBrandScene />
    </div>
  )
}
