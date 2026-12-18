import { useState } from 'react'
import { Link } from 'react-router-dom'
import { apiFetch } from '../api/client.js'
import { ErrorMessage, Loading } from '../components/RequestStates.jsx'
import SampleDataNotice from '../components/SampleDataNotice.jsx'
import { formatDate, formatDecimal } from '../utils/format.js'
import { formatWeek, getIsoWeek, getWeekCount } from '../utils/week.js'
import './MorningBrief.css'

// Poses de la semaine, dans l'ordre renvoyé par l'API (du lundi au vendredi).
function SiteList({ weekLabel, sites }) {
  return (
    <section className="brief-sites">
      <h3>Chantiers {weekLabel}</h3>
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

// Choix de la semaine : flèches précédente et suivante, la semaine écrite en dates.
// Le numéro (S49) reste affiché en petit, c'est celui des plannings de pose.
function WeekPicker({ year, week, currentWeek, disabled, onChange }) {
  const weekCount = getWeekCount(year)
  const label = formatWeek(year, week)
  return (
    <div className="week-picker" role="group" aria-labelledby="week-picker-title">
      <span id="week-picker-title" className="week-picker-title">
        Semaine des chantiers
      </span>
      <div className="week-picker-row">
        <button
          type="button"
          className="button button-secondary week-picker-arrow"
          aria-label="Semaine précédente"
          disabled={disabled || week <= 1}
          onClick={() => onChange(week - 1)}
        >
          ‹
        </button>
        <p className="week-picker-dates" aria-live="polite">
          {label.charAt(0).toUpperCase() + label.slice(1)}
          <span className="week-picker-number">
            S{week}
            {week === currentWeek && ' · semaine en cours'}
          </span>
        </p>
        <button
          type="button"
          className="button button-secondary week-picker-arrow"
          aria-label="Semaine suivante"
          disabled={disabled || week >= weekCount}
          onClick={() => onChange(week + 1)}
        >
          ›
        </button>
      </div>
      {week !== currentWeek && (
        <button
          type="button"
          className="week-picker-reset"
          disabled={disabled}
          onClick={() => onChange(currentWeek)}
        >
          Revenir à la semaine en cours
        </button>
      )}
    </div>
  )
}

function MorningBrief() {
  const [state, setState] = useState({ status: 'idle' })
  // La semaine en cours est calculée une fois, à l'ouverture de l'écran.
  const [today] = useState(() => getIsoWeek(new Date()))
  const [week, setWeek] = useState(today.week)

  // Le brief est généré seulement quand Bruno le demande.
  async function generateBrief(selectedWeek = week) {
    setState({ status: 'loading' })
    try {
      // GET /morning-brief ne dit pas si ses chiffres sont des exemples : on le lit dans /kpis.
      // Si /kpis échoue, le brief s'affiche quand même, sans le bandeau.
      const [brief, kpis] = await Promise.all([
        apiFetch(`/morning-brief?semaine=S${selectedWeek}`),
        apiFetch('/kpis').catch(() => null),
      ])
      setState({ status: 'success', brief, dataSource: kpis?.origine })
    } catch (error) {
      setState({ status: 'error', error })
    }
  }

  // Une fois le brief affiché, changer de semaine le régénère directement.
  function changeWeek(selectedWeek) {
    setWeek(selectedWeek)
    if (state.status === 'success') generateBrief(selectedWeek)
  }

  const { status, brief } = state
  return (
    <section>
      <h1>Brief du matin</h1>
      <p>Les devis en attente, les alertes et les indicateurs du jour en un coup d’œil.</p>
      <div className="brief-controls">
        <WeekPicker
          year={today.year}
          week={week}
          currentWeek={today.week}
          disabled={status === 'loading'}
          onChange={changeWeek}
        />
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
          <SiteList
            weekLabel={formatWeek(today.year, Number(brief.semaine.slice(1)))}
            sites={brief.chantiers}
          />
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
