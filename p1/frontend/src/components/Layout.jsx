import { useState } from 'react'
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { useTheme } from '../context/ThemeContext'

const NAV_GROUPS = [
  {
    label: 'Overview',
    items: [
      { to: '/', label: 'Dashboard', icon: 'bi-grid-1x2' },
      { to: '/analysis', label: 'Financial Analysis', icon: 'bi-bar-chart-line' },
    ],
  },
  {
    label: 'Documents',
    items: [
      { to: '/upload', label: 'Upload & Ingest', icon: 'bi-cloud-arrow-up' },
      { to: '/documents', label: 'Document Vault', icon: 'bi-folder2-open' },
    ],
  },
  {
    label: 'Intelligence',
    items: [
      { to: '/chat', label: 'AI Document Chat', icon: 'bi-chat-square-text' },
      { to: '/reports', label: 'Reports & Export', icon: 'bi-file-earmark-arrow-down' },
    ],
  },
]

const PAGE_TITLES = {
  '/': 'Executive Dashboard',
  '/upload': 'Document Ingestion',
  '/documents': 'Document Vault',
  '/analysis': 'Financial Analysis & Anomalies',
  '/chat': 'AI Document Assistant (RAG)',
  '/reports': 'Reports & Data Exports',
}

export default function Layout() {
  const { user, logout } = useAuth()
  const { theme, toggleTheme } = useTheme()
  const navigate = useNavigate()
  const location = useLocation()
  const [sidebarOpen, setSidebarOpen] = useState(false)

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  const initials = (user?.full_name || 'U')
    .split(' ')
    .map((p) => p[0])
    .join('')
    .slice(0, 2)
    .toUpperCase()

  const pageTitle =
    PAGE_TITLES[location.pathname] ||
    (location.pathname.startsWith('/documents/') ? 'Document Inspection' : 'Workspace')

  return (
    <div className="app-shell">
      <aside className={`app-sidebar p-3 ${sidebarOpen ? 'open' : ''}`}>
        <div className="d-flex align-items-center justify-content-between mb-3 px-2 pt-1">
          <Link to="/" className="d-flex align-items-center gap-2 text-decoration-none text-white">
            <span
              className="d-inline-flex align-items-center justify-content-center rounded-2"
              style={{ width: 30, height: 30, backgroundColor: '#0f766e' }}
            >
              <i className="bi bi-shield-check text-white"></i>
            </span>
            <div>
              <div className="fw-semibold lh-1" style={{ fontSize: '0.98rem' }}>FinDoc Intel</div>
              <div style={{ fontSize: '0.68rem', color: '#64748b' }}>Financial AI Platform</div>
            </div>
          </Link>
          <button
            className="btn btn-sm btn-outline-secondary d-lg-none"
            onClick={() => setSidebarOpen(false)}
          >
            <i className="bi bi-x-lg"></i>
          </button>
        </div>

        <nav className="nav flex-column flex-grow-1">
          {NAV_GROUPS.map((group) => (
            <div key={group.label} className="mb-1">
              <div className="sidebar-section-label">{group.label}</div>
              <div className="d-flex flex-column gap-1">
                {group.items.map((item) => (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    end={item.to === '/'}
                    className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`}
                    onClick={() => setSidebarOpen(false)}
                  >
                    <i className={`bi ${item.icon}`}></i>
                    <span>{item.label}</span>
                  </NavLink>
                ))}
              </div>
            </div>
          ))}
        </nav>

        <div className="border-top pt-3 mt-3 px-1" style={{ borderColor: '#1e293b !important' }}>
          <div className="d-flex align-items-center gap-2 mb-3 px-1">
            <div
              className="rounded-circle d-flex align-items-center justify-content-center fw-semibold text-white flex-shrink-0"
              style={{ width: 34, height: 34, backgroundColor: '#1e293b', fontSize: '0.78rem' }}
            >
              {initials}
            </div>
            <div className="min-w-0">
              <div className="text-white fw-medium text-truncate" style={{ fontSize: '0.84rem' }}>
                {user?.full_name}
              </div>
              <div className="text-truncate" style={{ fontSize: '0.72rem', color: '#64748b' }}>
                {user?.email}
              </div>
            </div>
          </div>
          <button className="btn btn-outline-secondary btn-sm w-100 text-light" onClick={handleLogout}>
            <i className="bi bi-box-arrow-right me-2"></i>Sign Out
          </button>
        </div>
      </aside>

      <div className="app-main">
        <header className="app-topbar d-flex align-items-center justify-content-between">
          <div className="d-flex align-items-center gap-3">
            <button
              className="btn btn-outline-secondary btn-sm d-lg-none"
              onClick={() => setSidebarOpen(true)}
            >
              <i className="bi bi-list"></i>
            </button>
            <span className="fw-semibold" style={{ fontSize: '0.92rem' }}>
              {pageTitle}
            </span>
          </div>

          <div className="d-flex align-items-center gap-2">
            <Link to="/upload" className="btn btn-fd-primary btn-sm d-none d-sm-inline-flex align-items-center gap-1">
              <i className="bi bi-plus-lg"></i>
              <span>Upload</span>
            </Link>
            <button
              className="btn btn-outline-secondary btn-sm"
              onClick={toggleTheme}
              title="Toggle Light/Dark Theme"
            >
              <i className={`bi ${theme === 'light' ? 'bi-moon-stars' : 'bi-sun'}`}></i>
            </button>
          </div>
        </header>

        <main className="p-3 p-md-4 flex-grow-1" style={{ maxWidth: 1440, width: '100%', margin: '0 auto' }}>
          <Outlet />
        </main>
      </div>
    </div>
  )
}
