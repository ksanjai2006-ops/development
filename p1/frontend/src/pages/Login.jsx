import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

export default function Login() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      await login(email, password)
      navigate('/')
    } catch (err) {
      setError(err.response?.data?.detail || 'Login failed. Check your credentials.')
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
          <div className="eyebrow-label text-teal-200 mb-2" style={{ color: '#5eead4' }}>
            Local-First Financial AI
          </div>
          <h2 className="fw-bold mb-3" style={{ letterSpacing: '-0.025em' }}>
            Turn unstructured financial documents into auditable intelligence.
          </h2>
          <p className="text-light opacity-75 small mb-4">
            Extract transactions from bank statements, invoices, and tax filings with OCR, detect anomalies automatically, and query your vault with grounded citations.
          </p>
          <div className="d-flex flex-column gap-2 small opacity-75">
            <div><i className="bi bi-check2-circle me-2 text-info"></i>Local LLM &amp; embeddings via Ollama + LangChain</div>
            <div><i className="bi bi-check2-circle me-2 text-info"></i>Strict page-level RAG citations with zero fabrication</div>
            <div><i className="bi bi-check2-circle me-2 text-info"></i>Exportable PDF executive reports &amp; CSV ledgers</div>
          </div>
        </div>

        <div className="small opacity-50">Private &bull; Encrypted Storage &bull; Per-User Isolation</div>
      </div>

      <div className="col-lg-7 d-flex align-items-center justify-content-center p-4">
        <div className="fd-card p-4 p-md-5" style={{ maxWidth: 420, width: '100%' }}>
          <div className="mb-4">
            <div className="eyebrow-label mb-1">Workspace Sign In</div>
            <h4 className="page-title mb-1">Welcome back</h4>
            <p className="text-body-secondary small mb-0">
              Enter your credentials to access your financial vault.
            </p>
          </div>

          {error && <div className="alert alert-danger py-2 small">{error}</div>}

          <form onSubmit={handleSubmit}>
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
              <label className="form-label small fw-medium">Password</label>
              <input
                type="password"
                className="form-control"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
              />
            </div>
            <button type="submit" className="btn btn-fd-primary w-100 py-2" disabled={loading}>
              {loading ? 'Signing in...' : 'Sign In'}
            </button>
          </form>

          <div className="text-center mt-4 small text-body-secondary">
            New to FinDoc Intel? <Link to="/register" className="fw-medium text-decoration-none">Create an account</Link>
          </div>
        </div>
      </div>
    </div>
  )
}
