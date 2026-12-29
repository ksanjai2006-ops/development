import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import api from '../api/client'
import StatusBadge from '../components/StatusBadge'

export default function DocumentDetail() {
  const { id } = useParams()
  const [doc, setDoc] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const loadDoc = () => {
    api
      .get(`/documents/${id}`)
      .then((res) => setDoc(res.data))
      .catch((err) => setError(err.response?.data?.detail || 'Failed to load document.'))
      .finally(() => setLoading(false))
  }

  useEffect(() => {
    loadDoc()
  }, [id])

  useEffect(() => {
    if (doc && (doc.status === 'queued' || doc.status === 'processing')) {
      const timer = setTimeout(loadDoc, 1500)
      return () => clearTimeout(timer)
    }
  }, [doc])

  const handleReprocess = async () => {
    await api.post(`/documents/${id}/reprocess`)
    loadDoc()
  }

  const handleExport = async (format) => {
    const res = await api.get(`/reports/export/${format}`, {
      params: { document_id: doc.id },
      responseType: 'blob',
    })
    const url = window.URL.createObjectURL(new Blob([res.data]))
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', `${doc.original_filename}.${format}`)
    document.body.appendChild(link)
    link.click()
    link.remove()
    window.URL.revokeObjectURL(url)
  }

  if (loading) return <div className="text-center py-5"><div className="spinner-border text-secondary" /></div>
  if (error) return <div className="alert alert-danger">{error}</div>
  if (!doc) return null

  return (
    <div>
      <div className="d-flex flex-wrap justify-content-between align-items-end gap-3 mb-4">
        <div>
          <Link to="/documents" className="small text-decoration-none d-inline-block mb-1">
            &larr; Back to Document Vault
          </Link>
          <h4 className="page-title mb-0">{doc.original_filename}</h4>
        </div>
        <div className="d-flex flex-wrap align-items-center gap-2">
          <StatusBadge status={doc.status} />
          <button className="btn btn-outline-secondary btn-sm" onClick={handleReprocess}>
            <i className="bi bi-arrow-clockwise me-1"></i>Reprocess
          </button>
          <button className="btn btn-outline-secondary btn-sm" onClick={() => handleExport('csv')}>
            <i className="bi bi-filetype-csv me-1"></i>CSV
          </button>
          <button className="btn btn-fd-primary btn-sm" onClick={() => handleExport('pdf')}>
            <i className="bi bi-file-earmark-pdf me-1"></i>PDF
          </button>
        </div>
      </div>

      {doc.error_message && <div className="alert alert-danger small">{doc.error_message}</div>}

      <div className="row g-4 mb-4">
        <div className="col-lg-7">
          <div className="fd-card h-100">
            <div className="fd-card-header">
              <span className="fw-semibold small">Executive Summary &amp; Metadata</span>
              <span className="small text-body-secondary text-capitalize">{doc.doc_type.replace('_', ' ')}</span>
            </div>
            <div className="p-3">
              <p className="small mb-3">{doc.summary || 'Processing in progress...'}</p>
              <div className="d-flex flex-wrap gap-3 small text-body-secondary border-top pt-2">
                <span>Pages: <strong className="text-body font-mono">{doc.page_count}</strong></span>
                <span>OCR Used: <strong className="text-body">{doc.ocr_used ? 'Yes' : 'No'}</strong></span>
                <span>Engine: <strong className="text-body font-mono">{doc.ai_provider_used || 'Pending'}</strong></span>
              </div>
            </div>
          </div>
        </div>

        <div className="col-lg-5">
          <div className="fd-card h-100">
            <div className="fd-card-header">
              <span className="fw-semibold small">Extracted Key Metrics</span>
            </div>
            <div className="p-3">
              <div className="row g-3 small">
                {Object.entries(doc.key_metrics || {}).map(([k, v]) => (
                  <div className="col-6" key={k}>
                    <div className="eyebrow-label" style={{ fontSize: '0.65rem' }}>{k.replace('_', ' ')}</div>
                    <div className="fw-semibold font-mono mt-1">
                      {v !== null && v !== undefined ? String(v) : '—'}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      </div>

      <div className="fd-card mb-4">
        <div className="fd-card-header">
          <span className="fw-semibold small">Extracted Transaction Ledger</span>
          <span className="small text-body-secondary font-mono">{doc.transactions?.length || 0} items</span>
        </div>
        {doc.transactions?.length === 0 ? (
          <div className="p-3 text-body-secondary small">No line-item transactions extracted.</div>
        ) : (
          <div className="table-responsive">
            <table className="table table-hover fd-table align-middle mb-0 small">
              <thead>
                <tr>
                  <th className="ps-3">Date</th>
                  <th>Description</th>
                  <th>Category</th>
                  <th>Type</th>
                  <th className="text-end">Amount</th>
                  <th className="text-end">Page</th>
                  <th className="pe-3">Audit</th>
                </tr>
              </thead>
              <tbody>
                {doc.transactions.map((tx) => (
                  <tr key={tx.id} className={tx.is_unusual ? 'table-warning' : ''}>
                    <td className="ps-3 font-mono">{tx.date || '—'}</td>
                    <td>{tx.description}</td>
                    <td><span className="badge bg-secondary-subtle text-body">{tx.category}</span></td>
                    <td className="text-capitalize">{tx.type}</td>
                    <td className={`text-end font-mono fw-semibold ${tx.type === 'income' ? 'text-success' : ''}`}>
                      ${tx.amount.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                    </td>
                    <td className="text-end font-mono text-body-secondary">p.{tx.page_number}</td>
                    <td className="pe-3">
                      {tx.is_unusual ? (
                        <span className="badge bg-warning text-dark" title={tx.unusual_reason}>
                          Flagged
                        </span>
                      ) : (
                        <span className="text-body-secondary">Verified</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {doc.raw_text_preview && (
        <div className="fd-card">
          <div className="fd-card-header">
            <span className="fw-semibold small">Extracted Text Preview</span>
          </div>
          <div className="p-3">
            <pre className="small font-mono bg-body-tertiary p-3 rounded mb-0" style={{ maxHeight: 260, overflow: 'auto' }}>
              {doc.raw_text_preview}
            </pre>
          </div>
        </div>
      )}
    </div>
  )
}
