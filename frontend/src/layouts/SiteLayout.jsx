import { Suspense, useEffect } from 'react'
import { Outlet, useLocation } from 'react-router-dom'
import SiteHeader from '../components/SiteHeader'
import SiteFooter from '../components/SiteFooter'
import WelcomeModal from '../components/WelcomeModal'

function RouteScrollReset() {
  const { pathname, hash } = useLocation()
  useEffect(() => {
    if (!hash) window.scrollTo(0, 0)
  }, [pathname, hash])
  return null
}

function RouteReadinessSignal({ ready, onRouteReadinessChange }) {
  useEffect(() => {
    onRouteReadinessChange(ready)
  }, [onRouteReadinessChange, ready])

  if (ready) return null
  return <section className="route-loading" role="status" aria-live="polite">Loading page…</section>
}

export default function SiteLayout({ onRouteReadinessChange }) {
  return (
    <>
      <a className="skip-link" href="#main-content">Skip to content</a>
      <SiteHeader />
      <main id="main-content">
        <Suspense fallback={<RouteReadinessSignal ready={false} onRouteReadinessChange={onRouteReadinessChange} />}>
          <Outlet />
          <RouteReadinessSignal ready onRouteReadinessChange={onRouteReadinessChange} />
        </Suspense>
      </main>
      <SiteFooter />
      <WelcomeModal />
      <RouteScrollReset />
    </>
  )
}
