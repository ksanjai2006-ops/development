import { useEffect, useState } from 'react'
import api from '../api/client'

export default function Reports() {
  const [docs, setDocs] = useState([])
  const [selectedDoc, setSelectedDoc] = useState('')
  const [downloading, setDownloading] = useState('')

  useEffect(() => {
    api.get('/documents').then((res) => setDocs(res.data)).catch(() => {})
  }, [])

  const downloadFile = async (format) => {
    setDownloading(format)
    try {
      const params = selectedDoc ? { document_id: selectedDoc } : {}
      const res = await api.get(`/reports/export/${format}`, {
        params,
        responseType: 'blob',
      })
      const url = window.URL.createObjectURL(new Blob([res.data]))
      const link = document.createElement('a')
      link.href = url
      link.setAttribute('download', format === 'pdf' ? 'financial_intelligence_report.pdf' : 'financial_report.csv')
      document.body.appendChild(link)
      link.click()
      link.remove()
      window.URL.revokeObjectURL(url)
    } finally {
      setDownloading('')
    }
  }

  return (
    <div style={{ maxWidth: 820 }}>
      <div className="mb-4">
        <div className="eyebrow-label mb-1">Export Center</div>
        <h4 className="page-title mb-0">Reports &amp; Data Export</h4>
      </div>

      <div className="fd-card p-4 mb-4">
        <label className="form-label small fw-medium">Export Scope</label>
        <select
          className="form-select"
          value={selectedDoc}
          onChange={(e) => setSelectedDoc(e.target.value)}
        >
          <option value="">All Documents (Full Portfolio Summary)</option>
          {docs.map((d) => (
            <option key={d.id} value={d.id}>
              {d.original_filename}
            </option>
          ))}
        </select>
      </div>

      <div className="row g-3">
        <div className="col-md-6">
          <div className="fd-card p-4 h-100 d-flex flex-column justify-content-between">
            <div>
              <div className="fd-kpi-icon mb-3"><i className="bi bi-file-earmark-pdf text-danger"></i></div>
              <h6 className="fw-semibold">Executive PDF Report</h6>
              <p className="small text-body-secondary mb-3">
                Formatted summary containing KPI totals, processed document inventory, and recent transaction ledger.
              </p>
            </div>
            <button
              className="btn btn-fd-primary w-100"
              disabled={!!downloading}
              onClick={() => downloadFile('pdf')}
            >
              {downloading === 'pdf' ? 'Generating PDF...' : 'Download PDF Report'}
            </button>
          </div>
        </div>

        <div className="col-md-6">
          <div className="fd-card p-4 h-100 d-flex flex-column justify-content-between">
            <div>
              <div className="fd-kpi-icon mb-3"><i className="bi bi-filetype-csv text-success"></i></div>
              <h6 className="fw-semibold">Structured CSV Ledger</h6>
              <p className="small text-body-secondary mb-3">
                UTF-8 CSV spreadsheet of all extracted dates, descriptions, categories, amounts, and anomaly flags.
              </p>
            </div>
            <button
              className="btn btn-outline-secondary w-100"
              disabled={!!downloading}
              onClick={() => downloadFile('csv')}
            >
              {downloading === 'csv' ? 'Exporting CSV...' : 'Export CSV Ledger'}
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
