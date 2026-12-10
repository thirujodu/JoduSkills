import { useEffect, useState } from 'react'
import { Navigate } from 'react-router-dom'
import { ArrowRight, BarChart3, Users } from 'lucide-react'
import useAuth from '../hooks/useAuth'
import { adminService } from '../services/api'
import { dashboardPathForRole } from '../utils/roleNavigation'

function StatCard({ label, value, note }) {
  return <article className="dashboard-panel admin-stat-card">
    <span>{label}</span>
    <strong>{value ?? 0}</strong>
    <small>{note}</small>
  </article>
}

export default function AdminDashboardPage() {
  const { user, loading } = useAuth()
  const role = user?.role
  const [stats, setStats] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    if (role !== 'ADMIN' && role !== 'CONTENT_MANAGER') return undefined
    let active = true
    adminService.dashboard()
      .then((result) => active && setStats(result))
      .catch((requestError) => active && setError(requestError.message))
    return () => { active = false }
  }, [role])

  if (!loading && user?.role !== 'ADMIN' && user?.role !== 'CONTENT_MANAGER') {
    return <Navigate to={dashboardPathForRole(user?.role)} replace />
  }

  return <main className="admin-dashboard container">
    <div className="admin-dashboard-heading">
      <div><span className="eyebrow">JODUSKILLS ADMINISTRATION</span><h1>Operations overview</h1><p>Aggregate learner, internship, payment and certificate status.</p></div>
      <a className="button button-outline" href="/admin/">Open Django Admin <ArrowRight size={15} /></a>
    </div>
    {error ? <section className="dashboard-panel" role="alert"><h2>Admin dashboard unavailable</h2><p>{error}</p></section>
      : !stats ? <div className="route-loading" role="status">Loading administration statistics…</div>
        : <>
          <div className="admin-dashboard-stats">
            <StatCard label="Students" value={stats.students} note="Registered student accounts" />
            <StatCard label="Internship enrollments" value={stats.enrollments.total} note={`${stats.enrollments.active} active · ${stats.enrollments.completed} completed`} />
            <StatCard label="Payments verified" value={stats.payments.verified} note={`Verified total: ₹${stats.payments.verified_amount || '0.00'}`} />
            <StatCard label="Certificates" value={stats.certificates.total} note={`${stats.certificates.valid} valid · ${stats.certificates.revoked} revoked`} />
          </div>
          <section className="dashboard-panel admin-operations-panel">
            <div className="panel-title"><div><span className="eyebrow">OPERATIONS</span><h2>Management tools</h2></div><BarChart3 size={19} /></div>
            <p>Student-level and transaction records remain available in the permission-controlled Django Admin.</p>
            <div className="admin-operations-links">
              <a href="/admin/"><Users size={17} /> Manage students, mentors, enrollments, submissions and certificates <ArrowRight size={14} /></a>
              <span>{stats.enrollments.awaiting_payment} enrollment(s) awaiting payment · {stats.payments.pending} payment(s) pending verification</span>
            </div>
          </section>
        </>}
  </main>
}
