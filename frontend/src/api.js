const BASE = import.meta.env.VITE_API_BASE || 'http://localhost:8811/api'

async function req(path, opts = {}) {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...opts,
  })
  if (!res.ok) {
    let detail = res.statusText
    try {
      const body = await res.json()
      detail = body.detail || detail
    } catch {}
    throw new Error(detail)
  }
  const ct = res.headers.get('content-type') || ''
  if (ct.includes('text/csv')) return res.text()
  if (res.status === 204) return null
  return res.json()
}

export const api = {
  listCustomers: () => req('/customers'),
  dataStatus: () => req('/data-status'),
  createRun: (customer_id, date_from, date_to) =>
    req('/runs', { method: 'POST', body: JSON.stringify({ customer_id, date_from, date_to }) }),
  getIntents: (runId) => req(`/runs/${runId}/intents`),
  getIntentCalls: (runId, intentId) => req(`/runs/${runId}/intents/${encodeURIComponent(intentId)}/calls`),
  getFullCall: (runId, callId) => req(`/runs/${runId}/calls/${encodeURIComponent(callId)}`),
  getRelated: (runId, intentId, exclude = []) =>
    req(`/runs/${runId}/related/${encodeURIComponent(intentId)}${exclude.length ? `?exclude=${exclude.join(',')}` : ''}`),
  exportRelatedCsv: (runId, selectedIds) => req(`/runs/${runId}/export/related.csv?selected=${selectedIds.join(',')}`),
  generateFaqs: (runId, intentIds) =>
    req(`/runs/${runId}/faqs/generate`, { method: 'POST', body: JSON.stringify({ intent_ids: intentIds }) }),
  listFaqs: (runId) => req(`/runs/${runId}/faqs`),
  updateFaq: (runId, faqId, patch) =>
    req(`/runs/${runId}/faqs/${faqId}`, { method: 'PUT', body: JSON.stringify(patch) }),
  candidateSources: (runId, faqId) => req(`/runs/${runId}/faqs/${faqId}/candidate-sources`),
  addSource: (runId, faqId, callId) =>
    req(`/runs/${runId}/faqs/${faqId}/sources`, { method: 'POST', body: JSON.stringify({ call_id: callId }) }),
  removeSource: (runId, faqId, snippetId) =>
    req(`/runs/${runId}/faqs/${faqId}/sources/${encodeURIComponent(snippetId)}`, { method: 'DELETE' }),
  exportFaqsCsv: (runId) => req(`/runs/${runId}/export/faqs.csv`),
  getQualitySummary: (runId) => req(`/runs/${runId}/quality`),
  getCoachingTriggers: (runId) => req(`/runs/${runId}/coaching-triggers`),
}

export function downloadCsv(filename, csvText) {
  const blob = new Blob([csvText], { type: 'text/csv' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  a.click()
  URL.revokeObjectURL(url)
}
