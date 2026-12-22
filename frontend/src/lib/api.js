// Small fetch wrapper: adds the access token, and on a 401 tries the refresh token once.
const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

const TOKENS_KEY = 'bsa_tokens'

export function getTokens() {
  try {
    return JSON.parse(localStorage.getItem(TOKENS_KEY)) || null
  } catch {
    return null
  }
}

export function setTokens(tokens) {
  if (tokens) localStorage.setItem(TOKENS_KEY, JSON.stringify(tokens))
  else localStorage.removeItem(TOKENS_KEY)
  window.dispatchEvent(new Event('auth-changed'))
}

export class ApiError extends Error {
  constructor(status, message) {
    super(message)
    this.status = status
  }
}

async function refreshTokens() {
  const tokens = getTokens()
  if (!tokens?.refresh_token) return false
  const res = await fetch(`${API_URL}/api/auth/refresh`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ refresh_token: tokens.refresh_token }),
  })
  if (!res.ok) {
    setTokens(null)
    return false
  }
  setTokens(await res.json())
  return true
}

export async function api(path, { method = 'GET', body, form, retry = true } = {}) {
  const headers = {}
  const token = getTokens()?.access_token
  if (token) headers.Authorization = `Bearer ${token}`
  if (body !== undefined) headers['Content-Type'] = 'application/json'

  let res
  try {
    res = await fetch(`${API_URL}${path}`, {
      method,
      headers,
      body: form ?? (body !== undefined ? JSON.stringify(body) : undefined),
    })
  } catch {
    throw new ApiError(0, 'Cannot reach the server. It may be waking up — try again in 30 seconds.')
  }

  if (res.status === 401 && retry && token && (await refreshTokens())) {
    return api(path, { method, body, form, retry: false })
  }
  if (res.status === 204) return null
  const data = await res.json().catch(() => ({}))
  if (!res.ok) {
    const detail = Array.isArray(data.detail) ? data.detail.map((d) => d.msg).join(', ') : data.detail
    throw new ApiError(res.status, detail || `Request failed (${res.status})`)
  }
  return data
}
