import { vi } from 'vitest'

// Remplace l'API. `routes` associe un chemin à une réponse, ou à une liste de réponses successives.
// Une réponse s'écrit { status, body } ; une instance d'Error simule une panne réseau.
export function mockApi(routes) {
  const queues = Object.fromEntries(
    Object.entries(routes).map(([path, replies]) => [path, [replies].flat()]),
  )
  const fetchMock = vi.fn(async (url) => {
    const queue = queues[new URL(url).pathname]
    if (!queue) throw new Error(`Route non prévue dans le test : ${url}`)
    const reply = queue.length > 1 ? queue.shift() : queue[0]
    if (reply instanceof Error) throw reply
    return new Response(JSON.stringify(reply.body), { status: reply.status ?? 200 })
  })
  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

export function countCalls(fetchMock, path) {
  return fetchMock.mock.calls.filter(([url]) => new URL(url).pathname === path).length
}

// Les montants français contiennent des espaces insécables : on les ramène à des espaces simples.
export function normalizeSpaces(text) {
  return text.replace(/\s+/g, ' ').trim()
}

export const SERVER_ERROR = {
  status: 503,
  body: { error: { code: 'DATA_UNAVAILABLE', message: 'Les devis sont indisponibles.' } },
}
