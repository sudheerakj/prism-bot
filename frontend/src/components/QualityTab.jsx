import { useEffect, useState } from 'react'
import { api } from '../api.js'

function scoreClass(score) {
  if (score == null) return ''
  if (score >= 85) return 'good'
  if (score >= 70) return 'warn'
  return 'bad'
}

export default function QualityTab({ runId }) {
  const [summary, setSummary] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    api.getQualitySummary(runId).then(setSummary).catch((e) => setError(e.message))
  }, [runId])

  if (error) return <div className="error-banner">{error}</div>
  if (!summary) return <div className="processing-step">Loading quality data…</div>

  const { overall, by_intent } = summary

  if (overall.evaluated_count === 0) {
    return (
      <div className="empty-state">
        <div>
          No quality scores in this data. This tab reads an optional <code>quality</code> field
          from your QM system (Verint, NICE, etc.) if present on the call JSON — see
          <code> backend/data/SCHEMA.md</code> for the field shape. Nothing to compute here until
          that data exists.
        </div>
      </div>
    )
  }

  return (
    <div>
      <div className="quality-summary-cards">
        <div className="quality-card">
          <div className="label">Avg quality score</div>
          <div className="value">{overall.avg_score}%</div>
        </div>
        <div className="quality-card">
          <div className="label">Pass rate</div>
          <div className="value">{overall.pass_rate}%</div>
        </div>
        <div className="quality-card">
          <div className="label">Evaluated</div>
          <div className="value">{overall.evaluated_count} / {overall.total_calls}</div>
          <div className="sub">calls scored by QM</div>
        </div>
        <div className="quality-card">
          <div className="label">Auto-fails</div>
          <div className="value">{overall.auto_fail_count}</div>
        </div>
      </div>

      <div style={{ fontSize: 13, fontWeight: 600, marginBottom: 8, color: 'var(--text-dim)' }}>By intent — worst first</div>
      {by_intent.map((i) => (
        <div className="quality-intent-row" key={i.id}>
          <div className="name">{i.name}</div>
          <span className={`score-pill ${scoreClass(i.avg_score)}`}>{i.avg_score}%</span>
          <div className="cat-breakdown">
            {Object.entries(i.category_avgs).map(([cat, score]) => (
              <span key={cat}>{cat.replace(/_/g, ' ')}: <b>{score}%</b></span>
            ))}
          </div>
          <div className="evaluated-note">
            {i.evaluated_count} of {i.total_calls} calls evaluated · pass rate {i.pass_rate}%
            {i.auto_fail_count > 0 && ` · ${i.auto_fail_count} auto-fail${i.auto_fail_count === 1 ? '' : 's'}`}
            {i.worst_category && ` · weakest: ${i.worst_category.replace(/_/g, ' ')}`}
          </div>
        </div>
      ))}
    </div>
  )
}
