export function ExampleCallsModal({ title, subtitle, snippets, onView, onClose }) {
  return (
    <div className="overlay" onClick={onClose}>
      <div className="modal" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div>
            <h2>{title}</h2>
            <div className="subtitle">{subtitle}</div>
          </div>
          <button className="modal-close" onClick={onClose}>✕</button>
        </div>
        <div className="modal-body">
          {snippets.map((s) => (
            <div className="snippet-item" key={s.id}>
              <div className="snippet-meta">{s.id} · {s.date} {s.time} · {s.duration}</div>
              <div className="snippet-line"><b>Customer:</b> {s.customer}</div>
              <div className="snippet-line"><b>Agent:</b> {s.agent}</div>
              <button className="btn-text" onClick={() => onView(s.id)}>View full call →</button>
            </div>
          ))}
          {snippets.length === 0 && <div className="empty-state">No example calls found.</div>}
        </div>
      </div>
    </div>
  )
}

export function AddSourceModal({ candidates, onAttach, onClose }) {
  return (
    <div className="overlay" onClick={onClose}>
      <div className="modal" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div>
            <h2>Add source call</h2>
            <div className="subtitle">Attach another evidencing call to this FAQ</div>
          </div>
          <button className="modal-close" onClick={onClose}>✕</button>
        </div>
        <div className="modal-body">
          {candidates.map((s) => (
            <div className="snippet-item" key={s.id}>
              <div className="snippet-meta">{s.id} · {s.date} {s.time} · {s.duration}</div>
              <div className="snippet-line"><b>Customer:</b> {s.customer}</div>
              <div className="snippet-line"><b>Agent:</b> {s.agent}</div>
              <button className="btn-secondary" onClick={() => onAttach(s.id)}>Attach</button>
            </div>
          ))}
          {candidates.length === 0 && <div className="empty-state">No remaining candidate calls for this intent — every evidencing call is already attached.</div>}
        </div>
      </div>
    </div>
  )
}

export function ComingSoonModal({ title, description, options, onClose }) {
  return (
    <div className="overlay" onClick={onClose}>
      <div className="modal" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div>
            <h2>{title}</h2>
            <div className="subtitle">Coming soon</div>
          </div>
          <button className="modal-close" onClick={onClose}>✕</button>
        </div>
        <div className="modal-body">
          <p style={{ fontSize: 13, lineHeight: 1.6 }}>{description}</p>
          {options && (
            <ul style={{ fontSize: 13, lineHeight: 1.7, paddingLeft: 18 }}>
              {options.map((o, i) => <li key={i}>{o}</li>)}
            </ul>
          )}
        </div>
      </div>
    </div>
  )
}

export function Toast({ message }) {
  if (!message) return null
  return <div className="toast">{message}</div>
}
