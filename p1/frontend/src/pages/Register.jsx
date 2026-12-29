import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

export default function Register() {
  const { register } = useAuth()
  const navigate = useNavigate()
  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      await register(fullName, email, password)
      navigate('/')
    } catch (err) {
      setError(err.response?.data?.detail || 'Registration failed.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-vh-100 row g-0">
      <div className="col-lg-5 d-none d-lg-flex flex-column justify-content-between p-5 auth-brand-panel">
        <div className="d-flex align-items-center gap-2">
          <span
            className="d-inline-flex align-items-center justify-content-center rounded-2"
            style={{ width: 34, height: 34, backgroundColor: '#0f766e' }}
          >
            <i className="bi bi-shield-check text-white"></i>
          </span>
          <span className="fw-semibold fs-5">FinDoc Intel</span>
        </div>

        <div>
          <div className="eyebrow-label mb-2" style={{ color: '#5eead4' }}>
            Private Financial Workspace
          </div>
          <h2 className="fw-bold mb-3" style={{ letterSpacing: '-0.025em' }}>
            Set up your isolated document intelligence environment.
          </h2>
          <p className="text-light opacity-75 small mb-0">
            Every account receives isolated storage, dedicated vector indexing, and full auditability across uploaded statements and reports.
          </p>
        </div>

        <div className="small opacity-50">FastAPI &bull; MongoDB &bull; LangChain &bull; Ollama</div>
      </div>

      <div className="col-lg-7 d-flex align-items-center justify-content-center p-4">
        <div className="fd-card p-4 p-md-5" style={{ maxWidth: 420, width: '100%' }}>
          <div className="mb-4">
            <div className="eyebrow-label mb-1">Onboarding</div>
            <h4 className="page-title mb-1">Create your account</h4>
            <p className="text-body-secondary small mb-0">
              Start analyzing financial documents in seconds.
            </p>
          </div>

          {error && <div className="alert alert-danger py-2 small">{error}</div>}

          <form onSubmit={handleSubmit}>
            <div className="mb-3">
              <label className="form-label small fw-medium">Full Name</label>
              <input
                type="text"
                className="form-control"
                required
                minLength={2}
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="Alex Morgan"
              />
            </div>
            <div className="mb-3">
              <label className="form-label small fw-medium">Work Email</label>
              <input
                type="email"
                className="form-control"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="analyst@company.com"
              />
            </div>
            <div className="mb-4">
              <label className="form-label small fw-medium">Password (8+ characters)</label>
              <input
                type="password"
                className="form-control"
                required
                minLength={8}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
              />
            </div>
            <button type="submit" className="btn btn-fd-primary w-100 py-2" disabled={loading}>
              {loading ? 'Creating account...' : 'Create Account'}
            </button>
          </form>

          <div className="text-center mt-4 small text-body-secondary">
            Already registered? <Link to="/login" className="fw-medium text-decoration-none">Sign in</Link>
          </div>
        </div>
      </div>
    </div>
  )
}
