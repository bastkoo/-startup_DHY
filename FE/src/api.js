const API_BASE = import.meta.env?.VITE_API_BASE_URL || '/api/v1'
const SESSION_KEY = 'safety-admin-session-v1'

export function getToken() {
  return sessionStorage.getItem(SESSION_KEY)
}

export function setToken(token) {
  if (token) sessionStorage.setItem(SESSION_KEY, token)
  else sessionStorage.removeItem(SESSION_KEY)
}

export async function api(path, { method = 'GET', data, formData, signal, anonymous = false } = {}) {
  let response
  try {
    response = await fetch(`${API_BASE}${path}`, {
      method, signal,
      ...(anonymous ? { credentials: 'omit', cache: 'no-store', referrerPolicy: 'no-referrer' } : {}),
      headers: { ...(data ? { 'Content-Type': 'application/json' } : {}),
        ...(!anonymous && getToken() ? { Authorization: `Bearer ${getToken()}` } : {}) },
      ...(formData ? { body: formData } : data ? { body: JSON.stringify(data) } : {}),
    })
  } catch (error) {
    if (error.name === 'AbortError') throw error
    throw new Error('Không kết nối được máy chủ. Kiểm tra kết nối và thử lại.')
  }
  if (response.status === 204) return null
  const payload = await response.json().catch(() => ({}))
  if (!response.ok) {
    if (!anonymous && response.status === 401 && !path.startsWith('/auth/login')) {
      setToken(null)
      window.dispatchEvent(new Event('session-expired'))
    }
    const error = new Error(payload.message || `Yêu cầu thất bại (${response.status}). Vui lòng thử lại.`)
    error.status = response.status
    throw error
  }
  return payload
}
