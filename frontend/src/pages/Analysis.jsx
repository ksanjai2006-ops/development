import { useEffect, useState } from 'react'
import api from '../api/client'
import { CategoryBreakdownChart, MonthlyCashFlowChart } from '../components/Charts'

export default function Analysis() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    api
      .get('/analysis/overview')
      .then((res) => setData(res.data))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <div className="text-center py-5"><div className="spinner-border text-secondary" /></div>
  if (!data) return null

  return (
    <div>
      <div className="mb-4">
        <div className="eyebrow-label mb-1">Analytics &amp; Risk</div>
        <h4 className="page-title mb-0">Financial Analysis &amp; Anomaly Review</h4>
      </div>

      <div className="row g-3 mb-4">
        <div className="col-md-4">
          <div className="fd-card p-3">
            <div className="eyebrow-label mb-1">Total Income</div>
            <div className="fs-4 fw-bold font-mono text-success">
              ${data.total_income.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
            </div>
          </div>
        </div>
        <div className="col-md-4">
          <div className="fd-card p-3">
            <div className="eyebrow-label mb-1">Total Expenses</div>
            <div className="fs-4 fw-bold font-mono text-danger">
              ${data.total_expense.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
            </div>
          </div>
        </div>
        <div className="col-md-4">
          <div className="fd-card p-3">
            <div className="eyebrow-label mb-1">Net Cash Flow</div>
            <div className={`fs-4 fw-bold font-mono ${data.net_cash_flow >= 0 ? 'text-success' : 'text-danger'}`}>
              ${data.net_cash_flow.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
            </div>
          </div>
        </div>
      </div>

      <div className="row g-4 mb-4">
        <div className="col-lg-7">
          <div className="fd-card h-100">
            <div className="fd-card-header">
              <span className="fw-semibold small">Monthly Trends</span>
            </div>
            <div className="p-3" style={{ height: 290 }}>
              <MonthlyCashFlowChart monthlySeries={data.monthly_series} />
            </div>
          </div>
        </div>
        <div className="col-lg-5">
          <div className="fd-card h-100">
            <div className="fd-card-header">
              <span className="fw-semibold small">Expense Categories</span>
            </div>
            <div className="p-3" style={{ height: 290 }}>
              <CategoryBreakdownChart categories={data.category_breakdown} />
            </div>
          </div>
        </div>
      </div>

      <div className="fd-card">
        <div className="fd-card-header">
          <span className="fw-semibold small">Unusual Transactions Flagged for Review</span>
          <span className="badge bg-warning-subtle text-warning border font-mono">{data.unusual_count}</span>
        </div>
        {data.unusual_transactions.length === 0 ? (
          <div className="p-3 text-body-secondary small">No unusual transactions detected across your documents.</div>
        ) : (
          <div className="table-responsive">
            <table className="table table-hover fd-table align-middle mb-0 small">
              <thead>
                <tr>
                  <th className="ps-3">Date</th>
                  <th>Description</th>
                  <th>Category</th>
                  <th className="text-end">Amount</th>
                  <th className="pe-3">Flag Reason</th>
                </tr>
              </thead>
              <tbody>
                {data.unusual_transactions.map((tx) => (
                  <tr key={tx.id}>
                    <td className="ps-3 font-mono">{tx.date || '—'}</td>
                    <td className="fw-medium">{tx.description}</td>
                    <td>{tx.category}</td>
                    <td className="text-end font-mono fw-semibold">
                      ${tx.amount.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
                    </td>
                    <td className="pe-3 text-warning-emphasis">{tx.unusual_reason}</td>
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
