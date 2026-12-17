import './RequestStates.css'

// Message affiché pendant un appel à l'API.
export function Loading({ text = 'Chargement…' }) {
  return (
    <p className="request-state request-loading" role="status">
      {text} <span className="request-hint">Le premier appel peut prendre une minute.</span>
    </p>
  )
}

// Message d'erreur, avec un bouton « Réessayer » si `onRetry` est fourni.
export function ErrorMessage({ error, onRetry }) {
  return (
    <div className="request-state request-error" role="alert">
      <p>{error.message}</p>
      {onRetry && (
        <button type="button" className="button" onClick={onRetry}>
          Réessayer
        </button>
      )}
    </div>
  )
}
