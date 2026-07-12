import { useState } from 'react'
import SetupScreen from './components/SetupScreen.jsx'
import IntentDiscovery from './components/IntentDiscovery.jsx'
import RelatedIntents from './components/RelatedIntents.jsx'
import Faqs from './components/Faqs.jsx'
import SoonPanel from './components/SoonPanel.jsx'
import TranscriptDrawer from './components/TranscriptDrawer.jsx'
import { Toast } from './components/Modals.jsx'

const TABS = [
  { id: 'discovery', label: 'Intent discovery' },
  { id: 'related', label: 'Related intents' },
  { id: 'faqs', label: 'FAQs' },
  { id: 'transactions', label: 'Transactions', soon: true },
  { id: 'coaching', label: 'Coaching triggers', soon: true },
  { id: 'quality', label: 'Quality', soon: true },
]

const SOON_COPY = {
  transactions: {
    icon: '📊',
    title: 'Transactions',
    description: 'Per-call transaction outcomes (resolved, escalated, transferred, abandoned) rolled up alongside intent volume — planned for a future release.',
  },
  coaching: {
    icon: '🎯',
    title: 'Coaching triggers',
    description: 'Automatic flags on calls that show coachable moments (missed policy step, tone, handle time outliers), surfaced back to team leads — planned for a future release.',
  },
  quality: {
    icon: '✅',
    title: 'Quality',
    description: 'QA scoring rolled up by intent, so teams can see where quality issues cluster — planned for a future release.',
  },
}

export default function App() {
  const [run, setRun] = useState(null)
  const [tab, setTab] = useState('discovery')
  const [selected, setSelected] = useState(new Set())
  const [viewingCallId, setViewingCallId] = useState(null)
  const [toast, setToast] = useState(null)

  const showToast = (msg) => {
    setToast(msg)
    setTimeout(() => setToast(null), 2200)
  }

  const changeScope = () => {
    setRun(null)
    setSelected(new Set())
    setTab('discovery')
  }

  if (!run) {
    return <SetupScreen onReady={setRun} />
  }

  return (
    <div className="app">
      <div className="topbar">
        <div className="brand">Prism Bot</div>
        <div className="scope-pill">
          <span>{run.customerName} · {run.date_from} → {run.date_to} · {run.call_count} calls</span>
          <button onClick={changeScope}>Change scope</button>
        </div>
      </div>

      <div className="tabbar">
        {TABS.map((t) => (
          <button key={t.id} className={`tab ${tab === t.id ? 'active' : ''}`} onClick={() => setTab(t.id)}>
            {t.label}{t.soon && <span className="soon-badge">SOON</span>}
          </button>
        ))}
      </div>

      <div className="workspace-body">
        {tab === 'discovery' && (
          <IntentDiscovery
            runId={run.run_id}
            selected={selected}
            setSelected={setSelected}
            onGoRelated={() => setTab('related')}
            onGoFaqs={() => setTab('faqs')}
            onViewCall={setViewingCallId}
          />
        )}
        {tab === 'related' && (
          <RelatedIntents
            runId={run.run_id}
            selected={selected}
            onGoDiscovery={() => setTab('discovery')}
            onViewCall={setViewingCallId}
          />
        )}
        {tab === 'faqs' && (
          <Faqs
            runId={run.run_id}
            selected={selected}
            onGoDiscovery={() => setTab('discovery')}
            onViewCall={setViewingCallId}
            showToast={showToast}
          />
        )}
        {tab in SOON_COPY && <SoonPanel {...SOON_COPY[tab]} />}
      </div>

      <TranscriptDrawer runId={run.run_id} callId={viewingCallId} onClose={() => setViewingCallId(null)} />
      <Toast message={toast} />
    </div>
  )
}
