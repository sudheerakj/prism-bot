import { useEffect, useState } from 'react'
import { api } from '../api.js'
import { ExampleCallsModal } from './Modals.jsx'

export default function IntentDiscovery({ runId, selected, setSelected, onGoRelated, onGoFaqs, onViewCall }) {
  const [intents, setIntents] = useState(null)
  const [expanded, setExpanded] = useState({})
  const [error, setError] = useState(null)
  const [modal, setModal] = useState(null) // { title, subtitle, snippets }

  useEffect(() => {
    api.getIntents(runId).then(setIntents).catch((e) => setError(e.message))
  }, [runId])

  const toggleExpand = (id) => setExpanded((e) => ({ ...e, [id]: !e[id] }))

  const toggleSelect = (id) => {
    setSelected((s) => {
      const next = new Set(s)
      next.has(id) ? next.delete(id) : next.add(id)
      return next
    })
  }

  const openCalls = async (intentId, name) => {
    try {
      const data = await api.getIntentCalls(runId, intentId)
      setModal({ title: name, subtitle: `${data.count} example call${data.count === 1 ? '' : 's'}`, snippets: data.snippets })
    } catch (e) {
      setError(e.message)
    }
  }

  if (error) return <div className="error-banner">{error}</div>
  if (!intents) return <div className="processing-step">Loading intents…</div>

  const selectedList = intents.filter((i) => selected.has(i.id))
  const selectionLabel = selectedList.length === 0 ? ''
    : selectedList.length === 1 ? selectedList[0].name
    : selectedList.length === 2 ? `${selectedList[0].name} and ${selectedList[1].name}`
    : `${selectedList[0].name}, ${selectedList[1].name} +${selectedList.length - 2} more`

  return (
    <div>
      {intents.map((intent) => (
        <div className="intent-row" key={intent.id}>
          <div className="intent-row-main">
            <input type="checkbox" checked={selected.has(intent.id)} onChange={() => toggleSelect(intent.id)} />
            <button className="chevron" onClick={() => toggleExpand(intent.id)}>{expanded[intent.id] ? '▾' : '▸'}</button>
            <div className="intent-name">{intent.name}</div>
            <div className="bar-track"><div className="bar-fill" style={{ width: `${intent.pct}%` }} /></div>
            <div className="intent-pct">{intent.pct}%</div>
            <div className="intent-calls">{intent.calls} calls</div>
            <button className="btn-text" onClick={() => openCalls(intent.id, intent.name)}>View</button>
          </div>
          {expanded[intent.id] && (
            <div className="sub-list">
              {intent.sub.map((sub) => (
                <div className="sub-row" key={sub.id}>
                  <div className="sub-name">{sub.name}</div>
                  <div className="sub-pct">{sub.pct}%</div>
                  <button className="btn-text" onClick={() => openCalls(sub.id, sub.name)}>View {sub.calls} calls</button>
                </div>
              ))}
              {intent.sub.length === 0 && <div className="sub-row"><div className="sub-name" style={{ color: 'var(--text-dim)' }}>No sub-intents in this window.</div></div>}
            </div>
          )}
        </div>
      ))}

      {selected.size > 0 && (
        <div className="selection-bar">
          <div>{selectionLabel} selected</div>
          <div className="actions">
            <button onClick={onGoRelated}>Related intents →</button>
            <button onClick={onGoFaqs}>Generate FAQs →</button>
          </div>
        </div>
      )}

      {modal && (
        <ExampleCallsModal
          title={modal.title}
          subtitle={modal.subtitle}
          snippets={modal.snippets}
          onView={onViewCall}
          onClose={() => setModal(null)}
        />
      )}
    </div>
  )
}
