import { useEffect, useState } from 'react'
import { api } from '../api.js'

export default function TranscriptDrawer({ runId, callId, onClose }) {
  const [call, setCall] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    if (!callId) return
    setCall(null)
    setError(null)
    api.getFullCall(runId, callId).then(setCall).catch((e) => setError(e.message))
  }, [runId, callId])

  if (!callId) return null

  return (
    <div className="drawer-overlay" onClick={onClose}>
      <div className="drawer" onClick={(e) => e.stopPropagation()}>
        <div className="drawer-header">
          <div style={{ display: 'flex', justifyContent: 'space-between' }}>
            <h2 style={{ margin: 0, fontSize: 16 }}>Call {callId}</h2>
            <button className="modal-close" onClick={onClose}>✕</button>
          </div>
          {call && (
            <>
              <div className="drawer-meta">
                <div><strong>Date</strong><br />{call.date}</div>
                <div><strong>Time</strong><br />{call.time}</div>
                <div><strong>Duration</strong><br />{call.duration}</div>
                <div><strong>Call ID</strong><br />{call.callId}</div>
              </div>
              <div className="pii-notice">PII masked: name, date of birth, and account/card numbers are redacted in this view.</div>
            </>
          )}
        </div>
        <div className="drawer-body">
          {error && <div className="error-banner">{error}</div>}
          {!call && !error && <div className="processing-step">Loading transcript…</div>}
          {call && call.turns.map((t, i) => (
            <div key={i} className={`turn ${t.speaker.toLowerCase()}`}>
              <div className="speaker">{t.speaker}</div>
              <div className="text">{t.text}</div>
            </div>
          ))}
        </div>
      </div>
    </div>
  )
}
