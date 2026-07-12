import { useEffect, useState } from 'react'
import { api } from '../api.js'

const PROCESSING_STEPS = [
  'Ingesting transcripts…',
  'Detecting intents…',
  'Clustering themes…',
  'Calculating frequency and trends…',
]

function defaultRange() {
  const to = new Date()
  const from = new Date()
  from.setMonth(from.getMonth() - 3)
  const fmt = (d) => d.toISOString().slice(0, 10)
  return { from: fmt(from), to: fmt(to) }
}

export default function SetupScreen({ onReady }) {
  const [customers, setCustomers] = useState([])
  const [customerId, setCustomerId] = useState('')
  const [dateFrom, setDateFrom] = useState('')
  const [dateTo, setDateTo] = useState('')
  const [error, setError] = useState(null)
  const [processing, setProcessing] = useState(false)
  const [stepIdx, setStepIdx] = useState(0)

  useEffect(() => {
    const d = defaultRange()
    setDateFrom(d.from)
    setDateTo(d.to)
    api.listCustomers()
      .then((cs) => {
        setCustomers(cs)
        if (cs.length) setCustomerId(cs[0].id)
      })
      .catch((e) => setError(e.message))
  }, [])

  useEffect(() => {
    if (!processing) return
    if (stepIdx >= PROCESSING_STEPS.length - 1) return
    const t = setTimeout(() => setStepIdx((i) => i + 1), 550)
    return () => clearTimeout(t)
  }, [processing, stepIdx])

  const runAnalysis = async () => {
    setError(null)
    setProcessing(true)
    setStepIdx(0)
    try {
      const run = await api.createRun(customerId, dateFrom, dateTo)
      const customer = customers.find((c) => c.id === customerId)
      onReady({ ...run, customerName: customer?.name || customerId })
    } catch (e) {
      setError(e.message)
      setProcessing(false)
    }
  }

  return (
    <div className="setup-screen">
      <div className="setup-card">
        {!processing && (
          <>
            <h1>Prism Bot</h1>
            <p className="sub">Analyze call transcripts to find automatable intents and draft FAQs.</p>
            {error && <div className="error-banner">{error}</div>}

            <div className="field">
              <label>Customer</label>
              {customers.length === 0 ? (
                <div className="hint">No customers found — add data/customers.json to the backend data folder.</div>
              ) : (
                <select value={customerId} onChange={(e) => setCustomerId(e.target.value)}>
                  {customers.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
                </select>
              )}
            </div>

            <div className="field">
              <label>Date range</label>
              <div className="date-row">
                <div>
                  <input type="date" value={dateFrom} onChange={(e) => setDateFrom(e.target.value)} />
                </div>
                <div>
                  <input type="date" value={dateTo} onChange={(e) => setDateTo(e.target.value)} />
                </div>
              </div>
              <div className="hint">Defaults to the last 3 months — usually the most reliable window for stable intent signal. Adjust as needed.</div>
            </div>

            <button className="btn-primary" disabled={!customerId || !dateFrom || !dateTo} onClick={runAnalysis}>
              Run analysis
            </button>
          </>
        )}

        {processing && (
          <div className="processing">
            <div className="spinner" />
            <div className="processing-step">{PROCESSING_STEPS[stepIdx]}</div>
          </div>
        )}
      </div>
    </div>
  )
}
