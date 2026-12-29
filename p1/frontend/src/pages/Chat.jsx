import { useEffect, useState } from 'react'
import api from '../api/client'

const SAMPLE_PROMPTS = [
  'What was the total payroll deposit?',
  'List all unusual or high-value transactions.',
  'Summarize the key balances and statement period.',
]

export default function Chat() {
  const [docs, setDocs] = useState([])
  const [selectedDoc, setSelectedDoc] = useState('')
  const [sessionId, setSessionId] = useState(null)
  const [messages, setMessages] = useState([])
  const [question, setQuestion] = useState('')
  const [asking, setAsking] = useState(false)
  const [error, setError] = useState('')
  const [activeCitation, setActiveCitation] = useState(null)

  useEffect(() => {
    api.get('/documents').then((res) => setDocs(res.data)).catch(() => {})
  }, [])

  const submitQuestion = async (text) => {
    const qText = text.trim()
    if (!qText || asking) return

    setQuestion('')
    setError('')
    setActiveCitation(null)
    setMessages((prev) => [...prev, { role: 'user', content: qText, citations: [] }])
    setAsking(true)

    try {
      const res = await api.post('/chat/ask', {
        question: qText,
        document_id: selectedDoc || null,
        session_id: sessionId,
      })
      setSessionId(res.data.session_id)
      setMessages((prev) => [
        ...prev,
        { role: 'assistant', content: res.data.answer, citations: res.data.citations || [] },
      ])
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to get AI response.')
    } finally {
      setAsking(false)
    }
  }

  const handleAsk = (e) => {
    e.preventDefault()
    submitQuestion(question)
  }

  return (
    <div className="d-flex flex-column" style={{ height: 'calc(100vh - 115px)' }}>
      <div className="d-flex flex-wrap justify-content-between align-items-end gap-2 mb-3">
        <div>
          <div className="eyebrow-label mb-1">Retrieval-Augmented Generation</div>
          <h4 className="page-title mb-0">AI Document Assistant</h4>
        </div>
        <div className="d-flex align-items-center gap-2">
          <select
            className="form-select form-select-sm"
            style={{ minWidth: 240 }}
            value={selectedDoc}
            onChange={(e) => {
              setSelectedDoc(e.target.value)
              setSessionId(null)
            }}
          >
            <option value="">Scope: All Processed Documents</option>
            {docs.map((d) => (
              <option key={d.id} value={d.id}>
                {d.original_filename}
              </option>
            ))}
          </select>
          {messages.length > 0 && (
            <button
              className="btn btn-outline-secondary btn-sm"
              onClick={() => {
                setMessages([])
                setSessionId(null)
                setActiveCitation(null)
              }}
            >
              New Thread
            </button>
          )}
        </div>
      </div>

      {error && <div className="alert alert-danger py-2 small">{error}</div>}

      <div className="fd-card p-3 p-md-4 flex-grow-1 overflow-auto mb-3">
        {messages.length === 0 ? (
          <div className="h-100 d-flex flex-column align-items-center justify-content-center text-center">
            <div className="fd-kpi-icon mb-3" style={{ width: 46, height: 46 }}>
              <i className="bi bi-chat-square-text fs-5"></i>
            </div>
            <h6 className="fw-semibold mb-1">Ask grounded questions across your financial vault</h6>
            <p className="text-body-secondary small mb-3" style={{ maxWidth: 460 }}>
              Every answer is retrieved from your indexed documents and includes exact source filename and page citations.
            </p>
            <div className="d-flex flex-wrap justify-content-center gap-2">
              {SAMPLE_PROMPTS.map((p) => (
                <button
                  key={p}
                  type="button"
                  className="btn btn-outline-secondary btn-sm"
                  onClick={() => submitQuestion(p)}
                >
                  {p}
                </button>
              ))}
            </div>
          </div>
        ) : (
          messages.map((m, idx) => (
            <div key={idx} className={`mb-3 d-flex flex-column ${m.role === 'user' ? 'align-items-end' : 'align-items-start'}`}>
              <div className="eyebrow-label mb-1" style={{ fontSize: '0.62rem' }}>
                {m.role === 'user' ? 'You' : 'FinDoc Assistant'}
              </div>
              <div
                className={`p-3 rounded-3 small ${
                  m.role === 'user' ? 'text-white' : 'bg-body-tertiary border'
                }`}
                style={{
                  maxWidth: '82%',
                  whiteSpace: 'pre-wrap',
                  backgroundColor: m.role === 'user' ? 'var(--fd-accent)' : undefined,
                }}
              >
                {m.content}
              </div>
              {m.citations?.length > 0 && (
                <div className="mt-2 d-flex flex-wrap gap-1">
                  {m.citations.map((c, cIdx) => (
                    <button
                      key={cIdx}
                      type="button"
                      className="btn btn-outline-secondary btn-sm py-0 px-2 font-mono"
                      style={{ fontSize: '0.72rem' }}
                      onClick={() => setActiveCitation(c)}
                    >
                      <i className="bi bi-file-earmark-text me-1"></i>
                      {c.filename} &middot; p.{c.page}
                    </button>
                  ))}
                </div>
              )}
            </div>
          ))
        )}
      </div>

      {activeCitation && (
        <div className="fd-card p-2 px-3 mb-2 small d-flex justify-content-between align-items-start gap-2">
          <div>
            <span className="fw-semibold font-mono">{activeCitation.filename} (Page {activeCitation.page}):</span>{' '}
            <span className="text-body-secondary">&ldquo;{activeCitation.snippet}&rdquo;</span>
          </div>
          <button className="btn-close btn-sm" onClick={() => setActiveCitation(null)} />
        </div>
      )}

      <form onSubmit={handleAsk} className="d-flex gap-2">
        <input
          type="text"
          className="form-control"
          placeholder="Ask a question about balances, transactions, taxes, or terms..."
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          disabled={asking}
        />
        <button className="btn btn-fd-primary px-4" type="submit" disabled={asking || !question.trim()}>
          {asking ? 'Retrieving...' : 'Ask'}
        </button>
      </form>
    </div>
  )
}
