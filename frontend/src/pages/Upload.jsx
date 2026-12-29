import { useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import api from '../api/client'

const ALLOWED_EXTS = ['.pdf', '.docx', '.txt', '.png', '.jpg', '.jpeg', '.webp']
const MAX_SIZE_MB = 25

export default function Upload() {
  const fileInputRef = useRef(null)
  const navigate = useNavigate()
  const [dragging, setDragging] = useState(false)
  const [selectedFile, setSelectedFile] = useState(null)
  const [docTypeHint, setDocTypeHint] = useState('')
  const [progress, setProgress] = useState(0)
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState('')

  const validateAndSelect = (file) => {
    setError('')
    if (!file) return
    const ext = '.' + file.name.split('.').pop().toLowerCase()
    if (!ALLOWED_EXTS.includes(ext)) {
      setError(`Unsupported file type (${ext}). Allowed: ${ALLOWED_EXTS.join(', ')}`)
      return
    }
    if (file.size > MAX_SIZE_MB * 1024 * 1024) {
      setError(`File exceeds ${MAX_SIZE_MB} MB limit.`)
      return
    }
    setSelectedFile(file)
  }

  const handleUpload = async () => {
    if (!selectedFile) return
    setUploading(true)
    setError('')
    setProgress(0)

    const formData = new FormData()
    formData.append('file', selectedFile)
    if (docTypeHint) formData.append('doc_type_hint', docTypeHint)

    try {
      const res = await api.post('/documents/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
        onUploadProgress: (evt) => {
          if (evt.total) setProgress(Math.round((evt.loaded * 100) / evt.total))
        },
      })
      navigate(`/documents/${res.data.id}`)
    } catch (err) {
      setError(err.response?.data?.detail || 'Upload failed.')
    } finally {
      setUploading(false)
    }
  }

  return (
    <div>
      <div className="mb-4">
        <div className="eyebrow-label mb-1">Ingestion Pipeline</div>
        <h4 className="page-title mb-0">Upload Financial Document</h4>
      </div>

      <div className="row g-4">
        <div className="col-lg-8">
          <div className="fd-card p-4">
            {error && <div className="alert alert-danger py-2 small">{error}</div>}

            <div
              className={`dropzone-area mb-3 ${dragging ? 'dragging' : ''}`}
              onDragOver={(e) => { e.preventDefault(); setDragging(true) }}
              onDragLeave={() => setDragging(false)}
              onDrop={(e) => {
                e.preventDefault()
                setDragging(false)
                validateAndSelect(e.dataTransfer.files[0])
              }}
              onClick={() => fileInputRef.current?.click()}
            >
              <i className="bi bi-cloud-arrow-up fs-1 d-block mb-2" style={{ color: 'var(--fd-accent)' }}></i>
              <div className="fw-semibold">
                {selectedFile ? selectedFile.name : 'Drop financial document here, or click to browse'}
              </div>
              <div className="small text-body-secondary mt-1">
                {selectedFile
                  ? `${(selectedFile.size / 1024).toFixed(1)} KB ready for ingestion`
                  : `Supports PDF, DOCX, TXT, PNG, JPG, WEBP up to ${MAX_SIZE_MB} MB`}
              </div>
              <input
                ref={fileInputRef}
                type="file"
                className="d-none"
                accept={ALLOWED_EXTS.join(',')}
                onChange={(e) => validateAndSelect(e.target.files[0])}
              />
            </div>

            <div className="mb-3">
              <label className="form-label small fw-medium">Document Classification Hint</label>
              <select
                className="form-select"
                value={docTypeHint}
                onChange={(e) => setDocTypeHint(e.target.value)}
              >
                <option value="">Auto-detect via AI</option>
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

            {uploading && (
              <div className="progress mb-3" style={{ height: 6 }}>
                <div className="progress-bar bg-success" style={{ width: `${progress}%` }} />
              </div>
            )}

            <button
              className="btn btn-fd-primary px-4"
              disabled={!selectedFile || uploading}
              onClick={handleUpload}
            >
              {uploading ? `Uploading (${progress}%)...` : 'Upload & Start Extraction'}
            </button>
          </div>
        </div>

        <div className="col-lg-4">
          <div className="fd-card p-4">
            <div className="eyebrow-label mb-2">Pipeline Guarantees</div>
            <h6 className="fw-semibold mb-3">What happens on upload</h6>
            <div className="d-flex flex-column gap-3 small text-body-secondary">
              <div className="d-flex gap-2">
                <i className="bi bi-shield-lock text-success mt-1"></i>
                <div><strong className="text-body">Signature Validation:</strong> Extension, MIME, and magic bytes are verified before storage.</div>
              </div>
              <div className="d-flex gap-2">
                <i className="bi bi-upc-scan text-primary mt-1"></i>
                <div><strong className="text-body">Automatic OCR:</strong> Scanned PDFs and receipt images are automatically processed with RapidOCR.</div>
              </div>
              <div className="d-flex gap-2">
                <i className="bi bi-diagram-3 text-info mt-1"></i>
                <div><strong className="text-body">Structured Extraction &amp; RAG:</strong> Transactions, key metrics, and page-indexed vector chunks are created for Q&amp;A.</div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
