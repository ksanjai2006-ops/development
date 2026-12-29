import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import api from '../api/client'
import StatusBadge from '../components/StatusBadge'

export default function Documents() {
  const [docs, setDocs] = useState([])
  const [loading, setLoading] = useState(true)
  const [q, setQ] = useState('')
  const [docType, setDocType] = useState('all')
  const [dateFrom, setDateFrom] = useState('')
  const [dateTo, setDateTo] = useState('')
  const [error, setError] = useState('')

  const fetchDocs = async () => {
    setLoading(true)
    setError('')
    try {
      const params = {}
      if (q) params.q = q
      if (docType !== 'all') params.doc_type = docType
      if (dateFrom) params.date_from = dateFrom
      if (dateTo) params.date_to = dateTo
      const res = await api.get('/documents', { params })
      setDocs(res.data)
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load documents.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchDocs()
  }, [docType])

  const handleDelete = async (id, name) => {
    if (!window.confirm(`Delete "${name}" and all its extracted data?`)) return
    try {
      await api.delete(`/documents/${id}`)
      setDocs((prev) => prev.filter((d) => d.id !== id))
    } catch (err) {
      alert(err.response?.data?.detail || 'Delete failed.')
    }
  }

  return (
    <div>
      <div className="d-flex flex-wrap justify-content-between align-items-end gap-2 mb-4">
        <div>
          <div className="eyebrow-label mb-1">Vault</div>
          <h4 className="page-title mb-0">Document Management</h4>
        </div>
        <Link to="/upload" className="btn btn-fd-primary btn-sm">
          <i className="bi bi-plus-lg me-1"></i>New Upload
        </Link>
      </div>

      <div className="fd-card p-3 mb-4">
        <div className="row g-2 align-items-end">
          <div className="col-md-4">
            <label className="form-label small mb-1 text-body-secondary">Search</label>
            <input
              type="text"
              className="form-control form-control-sm"
              placeholder="Filename or summary..."
              value={q}
              onChange={(e) => setQ(e.target.value)}
            />
          </div>
          <div className="col-md-3">
            <label className="form-label small mb-1 text-body-secondary">Document Type</label>
            <select className="form-select form-select-sm" value={docType} onChange={(e) => setDocType(e.target.value)}>
              <option value="all">All Types</option>
              <option value="bank_statement">Bank Statement</option>
              <option value="invoice">Invoice</option>
              <option value="financial_report">Financial Report</option>
              <option value="balance_sheet">Balance Sheet</option>
              <option value="income_statement">Income Statement</option>
              <option value="tax_document">Tax Document</option>
              <option value="expense_report">Expense Report</option>
              <option value="loan_statement">Loan Statement</option>
            </select>
          </div>
          <div className="col-md-2">
            <label className="form-label small mb-1 text-body-secondary">From</label>
            <input type="date" className="form-control form-control-sm" value={dateFrom} onChange={(e) => setDateFrom(e.target.value)} />
          </div>
          <div className="col-md-2">
            <label className="form-label small mb-1 text-body-secondary">To</label>
            <input type="date" className="form-control form-control-sm" value={dateTo} onChange={(e) => setDateTo(e.target.value)} />
          </div>
          <div className="col-md-1">
            <button className="btn btn-outline-secondary btn-sm w-100" onClick={fetchDocs}>Apply</button>
          </div>
        </div>
      </div>

      {error && <div className="alert alert-danger">{error}</div>}

      <div className="fd-card">
        {loading ? (
          <div className="text-center py-5"><div className="spinner-border text-secondary" /></div>
        ) : docs.length === 0 ? (
          <div className="text-center py-5 text-body-secondary small">
            <i className="bi bi-folder2 fs-2 d-block mb-2 opacity-50"></i>
            No documents match your filter criteria.
          </div>
        ) : (
          <div className="table-responsive">
            <table className="table table-hover fd-table align-middle mb-0 small">
              <thead>
                <tr>
                  <th className="ps-3">Filename</th>
                  <th>Classification</th>
                  <th className="text-end">Pages</th>
                  <th className="text-end">Transactions</th>
                  <th>Status</th>
                  <th>Uploaded</th>
                  <th className="text-end pe-3">Actions</th>
                </tr>
              </thead>
              <tbody>
                {docs.map((doc) => (
                  <tr key={doc.id}>
                    <td className="ps-3 fw-medium">
                      <Link to={`/documents/${doc.id}`} className="text-decoration-none">
                        {doc.original_filename}
                      </Link>
                      {doc.ocr_used && <span className="badge bg-info-subtle text-info ms-2">OCR</span>}
                    </td>
                    <td className="text-capitalize">{doc.doc_type.replace('_', ' ')}</td>
                    <td className="text-end font-mono">{doc.page_count}</td>
                    <td className="text-end font-mono">{doc.transaction_count}</td>
                    <td><StatusBadge status={doc.status} /></td>
                    <td className="font-mono text-body-secondary">{new Date(doc.uploaded_at).toLocaleDateString()}</td>
                    <td className="text-end pe-3">
                      <Link to={`/documents/${doc.id}`} className="btn btn-outline-secondary btn-sm me-1">
                        Inspect
                      </Link>
                      <button
                        className="btn btn-outline-danger btn-sm"
                        onClick={() => handleDelete(doc.id, doc.original_filename)}
                        title="Delete document"
                      >
                        <i className="bi bi-trash"></i>
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
