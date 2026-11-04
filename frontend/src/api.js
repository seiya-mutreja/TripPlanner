// fetch helpers for /api endpoints

export async function getJSON(path) {
  const res = await fetch(path)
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
