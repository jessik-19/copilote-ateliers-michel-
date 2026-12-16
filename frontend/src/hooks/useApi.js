import { useEffect, useState } from 'react'
import { apiFetch } from '../api/client.js'

// Appelle une route GET à l'ouverture de l'écran.
// Renvoie le statut ('loading', 'success' ou 'error'), les données ou l'erreur,
// et une fonction `reload` pour relancer l'appel.
export function useApi(path) {
  const [state, setState] = useState({ status: 'loading' })
  const [attempt, setAttempt] = useState(0)

  useEffect(() => {
    // Évite de mettre à jour un écran que l'utilisateur a déjà quitté.
    let isActive = true
    apiFetch(path)
      .then((data) => isActive && setState({ status: 'success', data }))
      .catch((error) => isActive && setState({ status: 'error', error }))
    return () => {
      isActive = false
    }
  }, [path, attempt])

  function reload() {
    setState({ status: 'loading' })
    setAttempt((count) => count + 1)
  }

  return { ...state, reload }
}
