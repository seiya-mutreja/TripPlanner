// fetch helpers for /api endpoints

// A 401 outside the login routes means the session ended; App.jsx shows the login page
function noticeExpiredSession(res, path) {
  if (res.status === 401 && !path.startsWith('/api/auth/')) {
    window.dispatchEvent(new Event('session-expired'))
  }
}

export async function getJSON(path) {
  const res = await fetch(path)
  noticeExpiredSession(res, path)
  if (!res.ok) {
    const data = await res.json().catch(() => null)
    throw new Error(errorMessage(data) || `GET ${path} failed: ${res.status}`)
  }
  return res.json()
}

// POST / PUT / DELETE with an optional JSON body.
// On failure, throws an Error whose message is the backend's explanation.
export async function sendJSON(method, path, body) {
  const res = await fetch(path, {
    method,
    headers: body ? { 'Content-Type': 'application/json' } : undefined,
    body: body ? JSON.stringify(body) : undefined,
  })
  noticeExpiredSession(res, path)
  const data = await res.json().catch(() => null)
  if (!res.ok) {
    throw new Error(errorMessage(data) || `${method} ${path} failed: ${res.status}`)
  }
  return data
}

// FastAPI errors are either { detail: "text" } (our HTTPExceptions)
// or { detail: [{ msg: "Value error, ..." }, ...] } (Pydantic 422s).
function errorMessage(data) {
  const detail = data?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail)) {
    return detail.map((d) => d.msg.replace(/^Value error, /, '')).join('; ')
  }
  return null
}
