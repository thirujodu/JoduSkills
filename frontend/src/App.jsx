import { lazy, useCallback, useState } from 'react'
import { BrowserRouter, Route, Routes, useLocation } from 'react-router-dom'
import SiteLayout from './layouts/SiteLayout'
import ProtectedRoute from './components/ProtectedRoute'
import SplashScreen from './components/SplashScreen'
import useAuth from './hooks/useAuth'

const HomePage = lazy(() => import('./pages/HomePage'))
const CoursesPage = lazy(() => import('./pages/CoursesPage'))
const CourseDetailPage = lazy(() => import('./pages/CourseDetailPage'))
const LearnPage = lazy(() => import('./pages/LearnPage'))
const InternshipsPage = lazy(() => import('./pages/InternshipsPage'))
const MyInternshipPage = lazy(() => import('./pages/MyInternshipPage'))
const MentorInternshipPage = lazy(() => import('./pages/MentorInternshipPage'))
const DashboardPage = lazy(() => import('./pages/DashboardPage'))
const AdminDashboardPage = lazy(() => import('./pages/AdminDashboardPage'))
const AuthPage = lazy(() => import('./pages/AuthPage'))
const ContentPage = lazy(() => import('./pages/ContentPage'))
const CertificateVerificationPage = lazy(() => import('./pages/CertificateVerificationPage'))
const NotFoundPage = lazy(() => import('./pages/NotFoundPage'))

function AuthRoute({ mode }) {
  const location = useLocation()
  return <AuthPage key={location.key} mode={mode} />
}

function App() {
  const { loading: authLoading } = useAuth()
  const [routeReady, setRouteReady] = useState(false)
  const [splashVisible, setSplashVisible] = useState(true)
  const handleRouteReadinessChange = useCallback((ready) => setRouteReady(ready), [])
  const handleSplashExit = useCallback(() => setSplashVisible(false), [])

  return (
    <>
      <div aria-hidden={splashVisible} inert={splashVisible}>
        <BrowserRouter>
          <Routes>
            <Route element={<SiteLayout onRouteReadinessChange={handleRouteReadinessChange} />}>
              <Route path="/" element={<HomePage />} />
              <Route path="/courses" element={<CoursesPage />} />
              <Route path="/courses/:slug" element={<CourseDetailPage />} />
              <Route path="/learn/:slug" element={<ProtectedRoute><LearnPage /></ProtectedRoute>} />
              <Route path="/internships" element={<InternshipsPage />} />
              <Route path="/internships/:programSlug" element={<InternshipsPage />} />
              <Route path="/my-internship" element={<ProtectedRoute><MyInternshipPage /></ProtectedRoute>} />
              <Route path="/mentor/internships" element={<ProtectedRoute><MentorInternshipPage /></ProtectedRoute>} />
              <Route path="/dashboard" element={<ProtectedRoute><DashboardPage /></ProtectedRoute>} />
              <Route path="/admin-dashboard" element={<ProtectedRoute><AdminDashboardPage /></ProtectedRoute>} />
              <Route path="/login" element={<AuthRoute mode="login" />} />
              <Route path="/register" element={<AuthRoute mode="register" />} />
              <Route path="/forgot-password" element={<AuthRoute mode="forgot" />} />
              <Route path="/reset-password" element={<AuthRoute mode="reset" />} />
              <Route path="/projects" element={<ContentPage type="projects" />} />
              <Route path="/certificates" element={<ContentPage type="certificates" />} />
              <Route path="/certificate-verification" element={<ContentPage type="verification" />} />
              <Route path="/certificate-verification/:token" element={<CertificateVerificationPage />} />
              <Route path="/about" element={<ContentPage type="about" />} />
              <Route path="/contact" element={<ContentPage type="contact" />} />
              <Route path="/faq" element={<ContentPage type="faq" />} />
              <Route path="/privacy" element={<ContentPage type="privacy" />} />
              <Route path="/terms" element={<ContentPage type="terms" />} />
              <Route path="/refund-policy" element={<ContentPage type="refund" />} />
              <Route path="*" element={<NotFoundPage />} />
            </Route>
          </Routes>
        </BrowserRouter>
      </div>
      {splashVisible && (
        <SplashScreen
          appReady={!authLoading && routeReady}
          onExitComplete={handleSplashExit}
        />
      )}
    </>
  )
}

export default App
