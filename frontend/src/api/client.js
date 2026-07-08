// Thin fetch wrapper for the FastAPI backend (proxied via Vite: /api -> :8000)

async function request(path, options = {}) {
  const res = await fetch(path, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  })
  if (!res.ok) {
    let detail = res.statusText
    try {
      const body = await res.json()
      detail = body.detail || detail
    } catch {
      /* non-JSON error body */
    }
    throw new Error(detail)
  }
  if (res.status === 204) return null
  return res.json()
}

export const api = {
  getHcps: () => request('/api/hcps'),
  getInteractions: () => request('/api/interactions'),
  createInteraction: (data) =>
    request('/api/interactions', { method: 'POST', body: JSON.stringify(data) }),
  updateInteraction: (id, data) =>
    request(`/api/interactions/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  deleteInteraction: (id) => request(`/api/interactions/${id}`, { method: 'DELETE' }),
  getFollowUps: () => request('/api/followups'),
  sendChat: (message, sessionId) =>
    request('/api/chat', {
      method: 'POST',
      body: JSON.stringify({ message, session_id: sessionId }),
    }),
}
