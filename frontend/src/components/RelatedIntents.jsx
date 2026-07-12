import { useEffect, useState } from 'react'
import { api, downloadCsv } from '../api.js'
import { ExampleCallsModal } from './Modals.jsx'

function RelatedItem({ runId, parentId, item, depth, onViewCall, setError }) {
  const [expanded, setExpanded] = useState(false)
  const [secondLevel, setSecondLevel] = useState(null)
  const [modal, setModal] = useState(null)

  const toggle = async () => {
    if (!expanded && !secondLevel) {
      try {
        const data = await api.getRelated(runId, item.id, [parentId])
        setSecondLevel(data.related)
      } catch (e) {
        setError(e.message)
      }
    }
    setExpanded((e) => !e)
  }

  const openCalls = async () => {
    try {
      const data = await api.getIntentCalls(runId, item.id)
      setModal({ title: item.name, subtitle: `${data.count} example call${data.count === 1 ? '' : 's'}`, snippets: data.snippets })
    } catch (e) {
      setError(e.message)
    }
  }

  return (
    <div className="related-item">
      <div className="related-item-main">
        {depth === 0 && <button className="chevron" onClick={toggle} style={{ border: 'none', background: 'none' }}>{expanded ? '▾' : '▸'}</button>}
        <div className="name">{item.name}</div>
        <div className="pct">{item.pct}% co-occurrence</div>
        <button className="btn-text" onClick={openCalls}>View</button>
      </div>
      {expanded && secondLevel && (
        <div className="related-sub">
          {secondLevel.length === 0 && <div style={{ fontSize: 12, color: 'var(--text-dim)' }}>No further related intents.</div>}
          {secondLevel.map((r) => (
            <RelatedItem key={r.id} runId={runId} parentId={item.id} item={r} depth={1} onViewCall={onViewCall} setError={setError} />
          ))}
        </div>
      )}
      {modal && (
        <ExampleCallsModal title={modal.title} subtitle={modal.subtitle} snippets={modal.snippets} onView={onViewCall} onClose={() => setModal(null)} />
      )}
    </div>
  )
}

export default function RelatedIntents({ runId, selected, allIntents, onGoDiscovery, onViewCall }) {
  const [error, setError] = useState(null)
  const [blocks, setBlocks] = useState(null)

  useEffect(() => {
    if (selected.size === 0) { setBlocks([]); return }
    Promise.all(
      [...selected].map((id) => api.getRelated(runId, id).then((d) => ({ ...d, topId: id })))
    ).then(setBlocks).catch((e) => setError(e.message))
  }, [runId, selected])

  const exportCsv = async () => {
    try {
      const csv = await api.exportRelatedCsv(runId, [...selected])
      downloadCsv('related_intents.csv', csv)
    } catch (e) {
      setError(e.message)
    }
  }

  if (selected.size === 0) {
    return (
      <div className="empty-state">
        <div>Select one or more intents on Intent Discovery to explore what they co-occur with.</div>
        <button className="btn-secondary" onClick={onGoDiscovery}>Go to Intent Discovery</button>
      </div>
    )
  }

  if (error) return <div className="error-banner">{error}</div>
  if (!blocks) return <div className="processing-step">Loading related intents…</div>

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'flex-end', marginBottom: 12 }}>
        <button className="btn-secondary" onClick={exportCsv}>Export CSV</button>
      </div>
      {blocks.map((b) => (
        <div className="related-block" key={b.topId}>
          <h3>{b.name} <span style={{ color: 'var(--text-dim)', fontWeight: 400, fontSize: 13 }}>({b.pct}% of volume)</span></h3>
          {b.related.length === 0 && <div style={{ fontSize: 13, color: 'var(--text-dim)' }}>No co-occurring intents found in this window.</div>}
          {b.related.map((r) => (
            <RelatedItem key={r.id} runId={runId} parentId={b.topId} item={r} depth={0} onViewCall={onViewCall} setError={setError} />
          ))}
        </div>
      ))}
    </div>
  )
}
