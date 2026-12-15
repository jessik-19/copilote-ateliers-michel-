// Client HTTP unique du front.
// L'URL vient de VITE_API_URL ; les erreurs suivent le contrat {"error": {"code", "message"}}.

const API_URL = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/+$/, '')

// L'API est sur l'offre gratuite de Render : le premier appel peut prendre ~1 minute.
const TIMEOUT_MS = 90_000

export class ApiError extends Error {
  constructor(code, message, status) {
    super(message)
    this.name = 'ApiError'
    this.code = code
    this.status = status
  }
}

export async function apiFetch(path, { method = 'GET', body, timeoutMs = TIMEOUT_MS } = {}) {
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), timeoutMs)

  let response
  try {
    response = await fetch(`${API_URL}${path}`, {
      method,
      headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: body === undefined ? undefined : JSON.stringify(body),
      signal: controller.signal,
    })
  } catch (err) {
    if (err.name === 'AbortError') {
      throw new ApiError('timeout', "L'API ne répond pas. Réessayez dans un instant.")
    }
    throw new ApiError('network', "Impossible de joindre l'API. Vérifiez votre connexion.")
  } finally {
    clearTimeout(timer)
  }

  const data = await response.json().catch(() => null)

  if (!response.ok) {
    const error = data?.error
    throw new ApiError(
      error?.code || `http_${response.status}`,
      error?.message || `Erreur de l'API (${response.status}).`,
      response.status,
    )
  }
  return data
}

export { API_URL }
