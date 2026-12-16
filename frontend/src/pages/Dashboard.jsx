import { ErrorMessage, Loading } from '../components/RequestStates.jsx'
import { useApi } from '../hooks/useApi.js'
import './Dashboard.css'

const euroFormat = new Intl.NumberFormat('fr-FR', {
  style: 'currency',
  currency: 'EUR',
  maximumFractionDigits: 0,
})
const numberFormat = new Intl.NumberFormat('fr-FR', { maximumFractionDigits: 1 })

function KpiCard({ title, value, detail, children }) {
  return (
    <article className="kpi-card">
      <h2>{title}</h2>
      <p className="kpi-value">{value}</p>
      {children}
      <p className="kpi-detail">{detail}</p>
    </article>
  )
}

// Les noms des champs de `kpis` sont ceux renvoyés par GET /kpis.
function KpiGrid({ kpis }) {
  const conversionRate = kpis.taux_transformation_pct
  // La largeur de la jauge reste entre 0 et 100 %.
  const gaugeWidth = Math.min(100, Math.max(0, conversionRate))

  return (
    <>
      <p className="period">
        Période : {kpis.periode} · {numberFormat.format(kpis.nb_devis)} devis au total
      </p>
      {/* 'mock' : l'API renvoie des valeurs d'exemple tant que la base SQL n'est pas branchée. */}
      {kpis.origine === 'mock' && (
        <p className="notice" role="note">
          Chiffres d’exemple : la base des devis n’est pas encore branchée.
        </p>
      )}
      <div className="kpi-grid">
        <KpiCard
          title="Devis en cours"
          value={numberFormat.format(kpis.devis_en_cours)}
          detail="Envoyés, sans réponse"
        />
        <KpiCard
          title="Montant en cours"
          value={euroFormat.format(kpis.montant_en_cours_ht)}
          detail="HT, devis sans réponse"
        />
        <KpiCard
          title="Taux de transformation"
          value={`${numberFormat.format(conversionRate)} %`}
          detail="Signés parmi les devis envoyés, signés ou refusés"
        >
          <div className="gauge" aria-hidden="true">
            <div style={{ width: `${gaugeWidth}%` }} />
          </div>
        </KpiCard>
        <KpiCard
          title="Chiffre d’affaires signé"
          value={euroFormat.format(kpis.ca_signe_ht)}
          detail="HT"
        />
      </div>
    </>
  )
}

function Dashboard() {
  const { status, data, error, reload } = useApi('/kpis')
  return (
    <section>
      <h1>Tableau de bord</h1>
      {status === 'loading' && <Loading text="Chargement des indicateurs…" />}
      {status === 'error' && <ErrorMessage error={error} onRetry={reload} />}
      {status === 'success' && <KpiGrid kpis={data} />}
    </section>
  )
}

export default Dashboard
