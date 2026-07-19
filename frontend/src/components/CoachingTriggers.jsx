import { useEffect, useState } from 'react'
import { api } from '../api.js'

function scoreClass(score) {
  if (score == null) return ''
  if (score >= 85) return 'good'
  if (score >= 70) return 'warn'
  return 'bad'
}

export default function CoachingTriggers({ runId, onViewCall }) {
  const [triggers, setTriggers] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    api.getCoachingTriggers(runId).then(setTriggers).catch((e) => setError(e.message))
  }, [runId])

  if (error) return <div className="error-banner">{error}</div>
  if (!triggers) return <div className="processing-step">Loading coaching triggers…</div>

  if (triggers.length === 0) {
    return (
      <div className="empty-state">
        <div>
          No coaching triggers in this window. Calls surface here when their QM quality data
          shows an auto-fail, a below-threshold overall score, a weak category, or a flagged
          issue — nothing in this data hit any of those, or no calls have quality scores yet.
        </div>
      </div>
    )
  }

  return (
    <div>
      <div style={{ fontSize: 13, color: 'var(--text-dim)', marginBottom: 12 }}>
        {triggers.length} call{triggers.length === 1 ? '' : 's'} flagged, worst first — straight from the QM quality data, not inferred.
      </div>
      {triggers.map((t) => (
        <div className="trigger-row" key={t.call_id}>
          <div className="trigger-row-main">
            <span className={`score-pill ${scoreClass(t.overall_score)}`}>{t.overall_score}%</span>
            <div className="meta">{t.call_id} · {t.date} {t.time}</div>
            <div className="intent-name">{t.intent_name}</div>
            <button className="btn-text" onClick={() => onViewCall(t.call_id)}>View call →</button>
          </div>
          <div className="trigger-reasons">
            {t.reasons.map((r, i) => <span className="reason-chip" key={i}>{r}</span>)}
          </div>
        </div>
      ))}
    </div>
  )
}
