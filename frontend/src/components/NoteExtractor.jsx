import { useState } from 'react'
import { apiFetch } from '../api/client.js'
import { SAMPLE_NOTES } from '../data/sampleNotes.js'
import { ErrorMessage, Loading } from './RequestStates.jsx'
import './NoteExtractor.css'

// Longueur maximale acceptée par POST /notes/extract.
const NOTE_MAX_LENGTH = 5000

// Liste titrée, affichée seulement si elle contient quelque chose.
function NoticeList({ title, items, className }) {
  if (!items?.length) return null
  return (
    <div className={className}>
      <h3>{title}</h3>
      <ul>
        {items.map((item) => (
          <li key={item}>{item}</li>
        ))}
      </ul>
    </div>
  )
}

// Ce que l'API a compris de la note, et ce qu'il reste à vérifier avant de chiffrer.
function ExtractionReport({ extraction }) {
  const { fiche } = extraction
  return (
    <div className="note-report" role="status">
      <p className="note-report-title">
        {extraction.pret
          ? 'Fiche remplie à partir de la note. Vérifiez-la avant de calculer le pré-devis.'
          : 'Fiche remplie en partie : complétez les champs vides avant de calculer.'}
      </p>
      <NoticeList
        className="note-blocking"
        title="À compléter avant de chiffrer"
        items={extraction.bloquants}
      />
      <NoticeList title="Valeurs retenues, à confirmer" items={extraction.a_confirmer} />
      <NoticeList title="Absent de la note" items={fiche.informations_manquantes} />
      <NoticeList title="Lignes non reprises" items={extraction.lignes_exclues} />
      {fiche.remarques && (
        <p>
          <strong>Remarques :</strong> {fiche.remarques}
        </p>
      )}
    </div>
  )
}

// Bruno colle sa note de visite ; l'API (POST /notes/extract) en tire la fiche du chantier.
// La fiche remplit le formulaire, mais le prix reste calculé par POST /quotes/preview.
function NoteExtractor({ disabled, onExtracted }) {
  const [note, setNote] = useState('')
  const [extraction, setExtraction] = useState({ status: 'idle' })
  const isLoading = extraction.status === 'loading'

  async function extractNote() {
    setExtraction({ status: 'loading' })
    try {
      const result = await apiFetch('/notes/extract', { method: 'POST', body: { note } })
      setExtraction({ status: 'success', result })
      onExtracted(result)
    } catch (error) {
      setExtraction({ status: 'error', error })
    }
  }

  function handleSubmit(event) {
    event.preventDefault()
    extractNote()
  }

  return (
    <section className="note-extractor no-print">
      <h2>Partir d’une note de chantier</h2>
      <form onSubmit={handleSubmit}>
        <fieldset className="note-fields" disabled={disabled || isLoading}>
          <div className="note-samples">
            <span>Exemples :</span>
            {SAMPLE_NOTES.map((sample) => (
              <button
                key={sample.label}
                type="button"
                className="button button-secondary"
                onClick={() => setNote(sample.text)}
              >
                {sample.label}
              </button>
            ))}
          </div>
          <label htmlFor="site-note">Note de visite</label>
          <textarea
            id="site-note"
            className="note-paper"
            rows="7"
            maxLength={NOTE_MAX_LENGTH}
            value={note}
            placeholder="visite Gaudin 14/10 : baie 240 alu, dépose ok, maison 1978…"
            onChange={(event) => setNote(event.target.value)}
          />
          <button type="submit" className="button" disabled={note.trim() === ''}>
            Transformer en fiche
          </button>
        </fieldset>
      </form>
      {isLoading && <Loading text="Lecture de la note…" />}
      {extraction.status === 'error' && (
        <ErrorMessage error={extraction.error} onRetry={extractNote} />
      )}
      {extraction.status === 'success' && <ExtractionReport extraction={extraction.result} />}
    </section>
  )
}

export default NoteExtractor
