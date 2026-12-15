import './SampleDataNotice.css'

// Prévient que les chiffres des devis sont des exemples.
// `source` est le champ `origine` de GET /kpis : 'mock' tant que la base SQL n'est pas branchée.
function SampleDataNotice({ source }) {
  if (source !== 'mock') return null
  return (
    <p className="notice" role="note">
      Chiffres d’exemple : la base des devis n’est pas encore branchée.
    </p>
  )
}

export default SampleDataNotice
