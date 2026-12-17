import { useState } from 'react'
import { Link } from 'react-router-dom'
import { apiFetch } from '../api/client.js'
import { ErrorMessage, Loading } from '../components/RequestStates.jsx'
import SampleDataNotice from '../components/SampleDataNotice.jsx'
import { formatDate, formatDecimal } from '../utils/format.js'
import './MorningBrief.css'

// Semaines acceptées par GET /morning-brief?semaine= (S1 à S53).
const WEEKS = Array.from({ length: 53 }, (_, index) => `S${index + 1}`)

// Poses de la semaine, dans l'ordre renvoyé par l'API (du lundi au vendredi).
function SiteList({ week, sites }) {
  return (
    <section className="brief-sites">
      <h3>Chantiers de la semaine {week}</h3>
      {sites.length === 0 ? (
        <p>Aucune pose prévue cette semaine.</p>
      ) : (
        <ul>
          {sites.map((site) => (
            <li key={`${site.jour}-${site.client}-${site.ouvrage}`} className="brief-site">
              <p className="brief-site-day">{site.jour}</p>
              <p className="brief-site-work">
                {site.ouvrage} · {site.client}
              </p>
              <p className="brief-site-detail">
                {[
                  site.adresse,
                  site.equipe,
                  site.heures_prevues != null && `${formatDecimal(site.heures_prevues)} h prévues`,
                ]
                  .filter(Boolean)
                  .join(' · ')}
              </p>
            </li>
          ))}
        </ul>
      )}
    </section>
  )
}

function MorningBrief() {
  const [state, setState] = useState({ status: 'idle' })
  // Vide : l'API prend la semaine en cours.
  const [week, setWeek] = useState('')

  // Le brief est généré seulement quand Bruno le demande.
  async function generateBrief(selectedWeek = week) {
    setState({ status: 'loading' })
    try {
      // GET /morning-brief ne dit pas si ses chiffres sont des exemples : on le lit dans /kpis.
      // Si /kpis échoue, le brief s'affiche quand même, sans le bandeau.
      const [brief, kpis] = await Promise.all([
        apiFetch(selectedWeek ? `/morning-brief?semaine=${selectedWeek}` : '/morning-brief'),
        apiFetch('/kpis').catch(() => null),
      ])
      setState({ status: 'success', brief, dataSource: kpis?.origine })
    } catch (error) {
      setState({ status: 'error', error })
    }
  }

  // Une fois le brief affiché, changer de semaine le régénère directement.
  function handleWeekChange(event) {
    setWeek(event.target.value)
    if (state.status === 'success') generateBrief(event.target.value)
  }

  const { status, brief } = state
  return (
    <section>
      <h1>Brief du matin</h1>
      <p>Les devis en attente, les alertes et les indicateurs du jour en un coup d’œil.</p>
      <div className="brief-controls">
        <label>
          Semaine des chantiers
          <select
            className="text-input"
            value={week}
            disabled={status === 'loading'}
            onChange={handleWeekChange}
          >
            <option value="">Semaine en cours</option>
            {WEEKS.map((weekNumber) => (
              <option key={weekNumber} value={weekNumber}>
                {weekNumber}
              </option>
            ))}
          </select>
        </label>
        {status !== 'error' && (
          <button
            type="button"
            className="button"
            disabled={status === 'loading'}
            onClick={() => generateBrief()}
          >
            {status === 'success' ? 'Actualiser le brief' : 'Générer le brief'}
          </button>
        )}
      </div>
      {status === 'loading' && <Loading text="Préparation du brief…" />}
      {status === 'error' && (
        <ErrorMessage error={state.error} onRetry={() => generateBrief()} />
      )}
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
          <SiteList week={brief.semaine} sites={brief.chantiers} />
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
