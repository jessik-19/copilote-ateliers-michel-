import { useEffect, useState } from 'react'
import { apiFetch } from '../api/client.js'

// Au-delà de ce délai, on prévient que l'API (offre gratuite) est en train de se réveiller.
const WAKE_UP_DELAY_MS = 5_000

const STATUS_LABELS = {
  loading: 'Connexion à l’API…',
  waking: 'L’API se réveille, cela peut prendre une minute…',
  online: 'API en ligne',
  offline: 'API indisponible',
}

// Pastille de l'en-tête : indique si GET /health répond.
function ApiStatus() {
  const [status, setStatus] = useState('loading')

  useEffect(() => {
    // Évite de mettre à jour le composant s'il n'est plus affiché.
    let isActive = true
    const wakeUpTimer = setTimeout(() => isActive && setStatus('waking'), WAKE_UP_DELAY_MS)

    apiFetch('/health')
      .then((data) => isActive && setStatus(data?.status === 'ok' ? 'online' : 'offline'))
      .catch(() => isActive && setStatus('offline'))
      .finally(() => clearTimeout(wakeUpTimer))

    return () => {
      isActive = false
      clearTimeout(wakeUpTimer)
    }
  }, [])

  return (
    <span className={`api-status api-status-${status}`} role="status">
      <span className="status-dot" aria-hidden="true" />
      {STATUS_LABELS[status]}
    </span>
  )
}

export default ApiStatus
