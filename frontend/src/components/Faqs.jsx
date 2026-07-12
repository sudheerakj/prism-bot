import { useEffect, useState } from 'react'
import { api, downloadCsv } from '../api.js'
import RichTextEditor from './RichTextEditor.jsx'
import { AddSourceModal, ComingSoonModal } from './Modals.jsx'

function FaqCard({ runId, faq, onChanged, onViewCall, showToast }) {
  const [open, setOpen] = useState(false)
  const [local, setLocal] = useState(faq)
  const [addSourceOpen, setAddSourceOpen] = useState(false)
  const [candidates, setCandidates] = useState([])
  const [saving, setSaving] = useState(false)

  useEffect(() => setLocal(faq), [faq])

  const patch = async (fields, opts = {}) => {
    const updated = await api.updateFaq(runId, faq.id, fields)
    onChanged(updated)
  }

  const save = async () => {
    setSaving(true)
    try {
      await patch({ question: local.question, internal: local.internal, customer: local.customer, mark_reviewed: true })
      showToast('FAQ saved and marked reviewed')
    } finally {
      setSaving(false)
    }
  }

  const openAddSource = async () => {
    const c = await api.candidateSources(runId, faq.id)
    setCandidates(c)
    setAddSourceOpen(true)
  }

  const attach = async (callId) => {
    const updated = await api.addSource(runId, faq.id, callId)
    onChanged(updated)
    setAddSourceOpen(false)
    showToast('Source attached')
  }

  const removeSource = async (snippetId) => {
    const updated = await api.removeSource(runId, faq.id, snippetId)
    onChanged(updated)
  }

  return (
    <div className="faq-card">
      <div className="faq-header">
        <button className="chevron" style={{ border: 'none', background: 'none' }} onClick={() => setOpen((o) => !o)}>{open ? '▾' : '▸'}</button>
        <input
          className="question-input"
          value={local.question}
          onChange={(e) => setLocal((l) => ({ ...l, question: e.target.value }))}
          onBlur={() => local.question !== faq.question && patch({ question: local.question })}
        />
        <span className={`badge ${faq.status}`}>{faq.status === 'reviewed' ? 'Reviewed' : 'Draft'}</span>
      </div>
      {open && (
        <>
          <div className="faq-body">
            <div className="faq-col">
              <label>Internal / agent guidance</label>
              <RichTextEditor value={local.internal} onChange={(html) => { setLocal((l) => ({ ...l, internal: html })); patch({ internal: html }) }} />
            </div>
            <div className="faq-col">
              <label>Customer-facing / IVA answer</label>
              <RichTextEditor value={local.customer} onChange={(html) => { setLocal((l) => ({ ...l, customer: html })); patch({ customer: html }) }} />
            </div>
          </div>
          <div style={{ padding: '0 16px 12px' }}>
            <label style={{ fontSize: 11, fontWeight: 700, textTransform: 'uppercase', color: 'var(--text-dim)' }}>Traceability — source calls</label>
            <div className="sources-chips" style={{ marginTop: 8 }}>
              {faq.sources.map((s) => (
                <div className="chip" key={s.snippetId}>
                  <button className="view-btn" onClick={() => onViewCall(s.snippetId)}>{s.snippetId}</button>
                  <button onClick={() => removeSource(s.snippetId)} title="Remove source">✕</button>
                </div>
              ))}
              <button className="add-source-chip" onClick={openAddSource}>+ Add source</button>
            </div>
          </div>
        </>
      )}
      <div className="faq-footer">
        <span style={{ fontSize: 12, color: 'var(--text-dim)' }}>{faq.savedAt ? `Saved ${faq.savedAt}` : 'Not yet saved'}</span>
        <button className="btn-secondary" onClick={save} disabled={saving}>{saving ? 'Saving…' : 'Save'}</button>
      </div>
      {addSourceOpen && (
        <AddSourceModal candidates={candidates} onAttach={attach} onClose={() => setAddSourceOpen(false)} />
      )}
    </div>
  )
}

export default function Faqs({ runId, selected, allIntents, onGoDiscovery, onViewCall, showToast }) {
  const [faqs, setFaqs] = useState(null)
  const [error, setError] = useState(null)
  const [generating, setGenerating] = useState(false)
  const [soonModal, setSoonModal] = useState(null)

  useEffect(() => {
    api.listFaqs(runId).then(setFaqs).catch((e) => setError(e.message))
  }, [runId])

  const generate = async () => {
    setGenerating(true)
    setError(null)
    try {
      const ids = selected.size > 0 ? [...selected] : []
      await api.generateFaqs(runId, ids)
      const fresh = await api.listFaqs(runId)
      setFaqs(fresh)
      showToast('FAQ drafts generated')
    } catch (e) {
      setError(e.message)
    } finally {
      setGenerating(false)
    }
  }

  const onChanged = (updated) => {
    setFaqs((fs) => fs.map((f) => (f.id === updated.id ? updated : f)))
  }

  const exportCsv = async () => {
    const csv = await api.exportFaqsCsv(runId)
    downloadCsv('faqs.csv', csv)
  }

  if (error) return <div className="error-banner">{error}</div>
  if (!faqs) return <div className="processing-step">Loading FAQs…</div>

  if (faqs.length === 0) {
    return (
      <div className="empty-state">
        <div>
          {selected.size === 0
            ? 'Nothing selected yet. Generate FAQs from a default set of top intents, or go select some first.'
            : `Generate FAQ drafts for ${selected.size} selected intent${selected.size === 1 ? '' : 's'}.`}
        </div>
        <div style={{ display: 'flex', gap: 8, justifyContent: 'center', marginTop: 12 }}>
          {selected.size === 0 && <button className="btn-secondary" onClick={onGoDiscovery}>Go to Intent Discovery</button>}
          <button className="btn-primary" style={{ width: 'auto' }} onClick={generate} disabled={generating}>
            {generating ? 'Generating…' : 'Generate FAQs'}
          </button>
        </div>
      </div>
    )
  }

  return (
    <div>
      <div className="faq-toolbar">
        <button className="btn-secondary" onClick={generate} disabled={generating}>{generating ? 'Generating…' : 'Generate more'}</button>
        <button className="btn-secondary" onClick={exportCsv}>Export CSV</button>
        <button className="btn-secondary" onClick={() => setSoonModal('iva')}>Push to IVA</button>
        <button className="btn-secondary" onClick={() => setSoonModal('km')}>Feed into knowledge management</button>
      </div>
      {faqs.map((f) => (
        <FaqCard key={f.id} runId={runId} faq={f} onChanged={onChanged} onViewCall={onViewCall} showToast={showToast} />
      ))}
      {soonModal === 'iva' && (
        <ComingSoonModal
          title="Push to IVA"
          description="Publish the customer-facing / IVA answer directly to your virtual assistant's knowledge source so it can be spoken or surfaced in chat as soon as an FAQ is reviewed."
          onClose={() => setSoonModal(null)}
        />
      )}
      {soonModal === 'km' && (
        <ComingSoonModal
          title="Feed into knowledge management"
          description="Publish the internal guidance into your knowledge management system. Two delivery modes are planned:"
          options={['Direct create — publish as a new article.', 'Compare & merge — check against existing KM articles, flag near-duplicates, and let a reviewer merge instead of creating a duplicate.']}
          onClose={() => setSoonModal(null)}
        />
      )}
    </div>
  )
}
