import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import api from '../api/client'
import StatusBadge from '../components/StatusBadge'
import { MonthlyCashFlowChart } from '../components/Charts'

export default function Dashboard() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    api
      .get('/dashboard/summary')
      .then((res) => setData(res.data))
      .catch((err) => setError(err.response?.data?.detail || 'Failed to load dashboard.'))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <div className="text-center py-5"><div className="spinner-border text-secondary" /></div>
  if (error) return <div className="alert alert-danger">{error}</div>

  const overview = data.financial_overview || {}
  const ollamaOnline = data.ollama_status?.status === 'online'
  const netFlow = overview.net_cash_flow || 0

  return (
    <div>
      <div className="d-flex flex-wrap justify-content-between align-items-end gap-3 mb-4">
        <div>
          <div className="eyebrow-label mb-1">Financial Summary</div>
          <h4 className="page-title mb-0">Portfolio &amp; Ingestion Overview</h4>
        </div>
        <div className="d-flex align-items-center gap-2">
          <span className="status-pill">
            <span
              className="status-dot"
              style={{ backgroundColor: ollamaOnline ? '#10b981' : '#f59e0b' }}
            />
            <span>Ollama: {ollamaOnline ? 'Connected' : 'Offline (Fallback)'}</span>
          </span>
          <Link to="/chat" className="btn btn-outline-secondary btn-sm">
            <i className="bi bi-chat-square-text me-1"></i>Ask AI
          </Link>
        </div>
      </div>

      <div className="row g-3 mb-4">
        <div className="col-sm-6 col-xl-3">
          <div className="fd-card p-3">
            <div className="d-flex justify-content-between align-items-start mb-2">
              <span className="eyebrow-label">Documents</span>
              <span className="fd-kpi-icon"><i className="bi bi-files"></i></span>
            </div>
            <div className="fs-3 fw-bold tabular-nums">{data.total_documents}</div>
            <div className="small text-body-secondary mt-1">
              {data.status_counts?.completed || 0} completed &bull; {data.status_counts?.processing || 0} active
            </div>
          </div>
        </div>

        <div className="col-sm-6 col-xl-3">
          <div className="fd-card p-3">
            <div className="d-flex justify-content-between align-items-start mb-2">
              <span className="eyebrow-label">Total Inflows</span>
              <span className="fd-kpi-icon text-success"><i className="bi bi-arrow-down-left"></i></span>
            </div>
            <div className="fs-3 fw-bold font-mono text-success">
              ${(overview.total_income || 0).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
            </div>
            <div className="small text-body-secondary mt-1">Verified credits &amp; revenue</div>
          </div>
        </div>

        <div className="col-sm-6 col-xl-3">
          <div className="fd-card p-3">
            <div className="d-flex justify-content-between align-items-start mb-2">
              <span className="eyebrow-label">Total Outflows</span>
              <span className="fd-kpi-icon text-danger"><i className="bi bi-arrow-up-right"></i></span>
            </div>
            <div className="fs-3 fw-bold font-mono text-danger">
              ${(overview.total_expense || 0).toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
            </div>
            <div className="small text-body-secondary mt-1">
              {overview.transaction_count || 0} total line items
            </div>
          </div>
        </div>

        <div className="col-sm-6 col-xl-3">
          <div className="fd-card p-3">
            <div className="d-flex justify-content-between align-items-start mb-2">
              <span className="eyebrow-label">Net Cash Flow</span>
              <span className="fd-kpi-icon text-warning"><i className="bi bi-exclamation-diamond"></i></span>
            </div>
            <div className={`fs-3 fw-bold font-mono ${netFlow >= 0 ? 'text-success' : 'text-danger'}`}>
              ${netFlow.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
            </div>
            <div className="small mt-1">
              <Link to="/analysis" className="text-decoration-none">
                {overview.unusual_count || 0} anomalies flagged &rarr;
              </Link>
            </div>
          </div>
        </div>
      </div>

      <div className="row g-4">
        <div className="col-lg-7">
          <div className="fd-card h-100">
            <div className="fd-card-header">
              <span className="fw-semibold small">Monthly Cash Flow</span>
              <Link to="/analysis" className="small text-decoration-none">Full breakdown</Link>
            </div>
            <div className="p-3" style={{ height: 300 }}>
              <MonthlyCashFlowChart monthlySeries={overview.monthly_series || []} />
            </div>
          </div>
        </div>

        <div className="col-lg-5">
          <div className="fd-card h-100">
            <div className="fd-card-header">
              <span className="fw-semibold small">Recent Documents</span>
              <Link to="/documents" className="small text-decoration-none">Open vault</Link>
            </div>
            <div className="p-3">
              {data.recent_documents?.length === 0 ? (
                <div className="text-center py-4 text-body-secondary small">
                  <i className="bi bi-inbox fs-2 d-block mb-2 opacity-50"></i>
                  No documents ingested yet. <Link to="/upload">Upload your first file</Link>.
                </div>
              ) : (
                <div className="table-responsive">
                  <table className="table table-sm fd-table align-middle mb-0 small">
                    <thead>
                      <tr>
                        <th>Document</th>
                        <th>Status</th>
                        <th className="text-end">Items</th>
                      </tr>
                    </thead>
                    <tbody>
                      {data.recent_documents.map((doc) => (
                        <tr key={doc.id}>
                          <td>
                            <Link to={`/documents/${doc.id}`} className="fw-medium text-decoration-none d-block text-truncate" style={{ maxWidth: 210 }}>
                              {doc.original_filename}
                            </Link>
                            <span className="text-body-secondary" style={{ fontSize: '0.72rem' }}>
                              {doc.doc_type.replace('_', ' ')} &bull; {doc.page_count}p
                            </span>
                          </td>
                          <td><StatusBadge status={doc.status} /></td>
                          <td className="text-end font-mono">{doc.transaction_count}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
