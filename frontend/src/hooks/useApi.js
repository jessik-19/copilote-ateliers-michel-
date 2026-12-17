import { useEffect, useState } from 'react'
import { apiFetch } from '../api/client.js'

// Appelle une route GET à l'ouverture de l'écran, puis à chaque changement de `path`.
// Renvoie le statut ('loading', 'success' ou 'error'), les données ou l'erreur,
// `isUpdating` quand de nouvelles données sont en route alors que les anciennes restent affichées,
// et une fonction `reload` pour relancer l'appel.
export function useApi(path) {
  const [state, setState] = useState({ status: 'loading', path })
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    // Évite d'afficher une réponse arrivée après un changement d'écran ou de filtre.
    let isActive = true
    apiFetch(path)
      .then((data) => isActive && setState({ status: 'success', data, path }))
      .catch((error) => isActive && setState({ status: 'error', error, path }))
    return () => {
      isActive = false
    }
  }, [path, attempt])

  function reload() {
    setState({ status: 'loading', path })
    setAttempt((count) => count + 1)
  }

  // Une erreur concerne la requête qui l'a produite : après un changement de filtre, on attend la nouvelle.
  const isCurrent = state.path === path
  if (state.status === 'error' && !isCurrent) return { status: 'loading', reload }
  return { ...state, isUpdating: !isCurrent, reload }
}
