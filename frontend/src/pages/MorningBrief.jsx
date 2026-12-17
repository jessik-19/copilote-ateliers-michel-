import { useState } from 'react'
import { Link } from 'react-router-dom'
import { apiFetch } from '../api/client.js'
import { ErrorMessage, Loading } from '../components/RequestStates.jsx'
import SampleDataNotice from '../components/SampleDataNotice.jsx'
import { formatDate } from '../utils/format.js'
import './MorningBrief.css'

function MorningBrief() {
  const [state, setState] = useState({ status: 'idle' })

  // Le brief est généré seulement quand Bruno le demande.
  async function generateBrief() {
    setState({ status: 'loading' })
    try {
      // GET /morning-brief ne dit pas si ses chiffres sont des exemples : on le lit dans /kpis.
      // Si /kpis échoue, le brief s'affiche quand même, sans le bandeau.
      const [brief, kpis] = await Promise.all([
        apiFetch('/morning-brief'),
        apiFetch('/kpis').catch(() => null),
      ])
      setState({ status: 'success', brief, dataSource: kpis?.origine })
    } catch (error) {
      setState({ status: 'error', error })
    }
  }

  const { status, brief } = state
  return (
    <section>
      <h1>Brief du matin</h1>
      <p>Les devis en attente, les alertes et les indicateurs du jour en un coup d’œil.</p>
      {status !== 'error' && (
        <button
          type="button"
          className="button"
          disabled={status === 'loading'}
          onClick={generateBrief}
        >
          {status === 'success' ? 'Actualiser le brief' : 'Générer le brief'}
        </button>
      )}
      {status === 'loading' && <Loading text="Préparation du brief…" />}
      {status === 'error' && <ErrorMessage error={state.error} onRetry={generateBrief} />}
      {status === 'success' && (
        <article className="brief panel">
          <h2>{formatDate(brief.date)}</h2>
          <SampleDataNotice source={state.dataSource} />
          <p className="brief-summary">{brief.resume}</p>
          <ul>
            {brief.points.map((point) => (
              <li key={point}>{point}</li>
            ))}
          </ul>
          <div className="button-row">
            <Link className="button button-secondary" to="/alertes">
              Voir les alertes
            </Link>
            <Link className="button button-secondary" to="/">
              Voir le tableau de bord
            </Link>
          </div>
        </article>
      )}
    </section>
  )
}

export default MorningBrief
