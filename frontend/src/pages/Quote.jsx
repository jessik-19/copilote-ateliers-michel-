import { useState } from 'react'
import { apiFetch } from '../api/client.js'
import NoteExtractor from '../components/NoteExtractor.jsx'
import ProductSketch from '../components/ProductSketch.jsx'
import QuotePreview from '../components/QuotePreview.jsx'
import { ErrorMessage, Loading } from '../components/RequestStates.jsx'
import { PRODUCTS } from '../data/products.js'
import { buildFormFromExtraction } from '../utils/noteExtraction.js'
import './Quote.css'

const CATEGORIES = [...new Set(PRODUCTS.map((product) => product.category))]

// Nombre de lignes accepté par POST /quotes/preview.
const MAX_LINES = 50

const EMPTY_SITE = {
  client: '',
  housingAge: '',
  usage: 'logement',
  floor: '0',
  hasElevator: false,
  isCityCenter: false,
}

function createLine() {
  return {
    id: crypto.randomUUID(),
    productRef: '',
    quantity: '1',
    fullRemoval: false,
    // Texte de la note d'où vient la ligne, quand elle a été remplie par POST /notes/extract.
    noteText: '',
  }
}

// Traduit le formulaire vers les noms de champs attendus par POST /quotes/preview.
function buildRequest(site, lines) {
  return {
    chantier: {
      client: site.client.trim(),
      age_logement_ans: Number(site.housingAge),
      usage: site.usage,
      etage: Number(site.floor),
      ascenseur: site.hasElevator,
      hyper_centre: site.isCityCenter,
    },
    lignes: lines.map((line) => ({
      ref_produit: line.productRef,
      quantite: Number(line.quantity),
      depose_totale: line.fullRemoval,
    })),
  }
}

function QuoteLine({ line, number, onChange, onRemove }) {
  return (
    <fieldset className="quote-line">
      <legend>Produit {number}</legend>
      {line.noteText && (
        <p className="quote-line-note">Lu dans la note : « {line.noteText} »</p>
      )}
      <ProductSketch productRef={line.productRef} />
      <label className="field field-wide">
        Produit
        <select
          required
          value={line.productRef}
          onChange={(event) => onChange({ productRef: event.target.value })}
        >
          <option value="">Choisir un produit</option>
          {CATEGORIES.map((category) => (
            <optgroup key={category} label={category}>
              {PRODUCTS.filter((product) => product.category === category).map((product) => (
                <option key={product.ref} value={product.ref}>
                  {product.name}
                </option>
              ))}
            </optgroup>
          ))}
        </select>
      </label>
      <label className="field field-narrow">
        Quantité
        <input
          type="number"
          required
          min="1"
          max="100"
          value={line.quantity}
          onChange={(event) => onChange({ quantity: event.target.value })}
        />
      </label>
      <label className="checkbox">
        <input
          type="checkbox"
          checked={line.fullRemoval}
          onChange={(event) => onChange({ fullRemoval: event.target.checked })}
        />
        Dépose totale de l’ancien dormant
      </label>
      {onRemove && (
        <button type="button" className="button button-secondary" onClick={onRemove}>
          Retirer
        </button>
      )}
    </fieldset>
  )
}

function Quote() {
  const [site, setSite] = useState(EMPTY_SITE)
  const [lines, setLines] = useState(() => [createLine()])
  const [preview, setPreview] = useState({ status: 'idle' })
  const [isValidated, setIsValidated] = useState(false)

  const isLoading = preview.status === 'loading'

  // Toute modification efface l'aperçu : Bruno ne peut pas valider un montant périmé.
  function resetPreview() {
    setPreview({ status: 'idle' })
    setIsValidated(false)
  }

  function updateSite(changes) {
    setSite((current) => ({ ...current, ...changes }))
    resetPreview()
  }

  function updateLine(id, changes) {
    setLines((list) => list.map((line) => (line.id === id ? { ...line, ...changes } : line)))
    resetPreview()
  }

  // Remplace la saisie par la fiche tirée de la note ; Bruno la relit avant de chiffrer.
  function applyExtraction(extraction) {
    const form = buildFormFromExtraction(extraction)
    const extractedLines = form.lines
      .slice(0, MAX_LINES)
      .map((line) => ({ id: crypto.randomUUID(), ...line }))
    setSite(form.site)
    setLines(extractedLines.length > 0 ? extractedLines : [createLine()])
    resetPreview()
  }

  function addLine() {
    setLines((list) => [...list, createLine()])
    resetPreview()
  }

  function removeLine(id) {
    setLines((list) => list.filter((line) => line.id !== id))
    resetPreview()
  }

  async function fetchPreview() {
    setIsValidated(false)
    setPreview({ status: 'loading' })
    try {
      const quote = await apiFetch('/quotes/preview', {
        method: 'POST',
        body: buildRequest(site, lines),
      })
      setPreview({ status: 'success', quote })
    } catch (error) {
      setPreview({ status: 'error', error })
    }
  }

  // Le navigateur vérifie les champs obligatoires avant d'appeler cette fonction.
  function handleSubmit(event) {
    event.preventDefault()
    fetchPreview()
  }

  return (
    <section>
      <h1 className="no-print">Pré-devis</h1>

      <NoteExtractor disabled={isLoading} onExtracted={applyExtraction} />

      <form className="quote-form no-print" onSubmit={handleSubmit}>
        {/* Le formulaire est bloqué pendant le calcul, pour que l'aperçu corresponde à la saisie. */}
        <fieldset className="quote-fields" disabled={isLoading}>
          <fieldset className="quote-site">
            <legend>Fiche du chantier</legend>
            <label className="field field-wide">
              Client
              <input
                required
                pattern=".*\S.*"
                title="Indiquez le nom du client"
                autoComplete="off"
                value={site.client}
                onChange={(event) => updateSite({ client: event.target.value })}
              />
            </label>
            <label className="field">
              Âge du logement (années)
              <input
                type="number"
                required
                min="0"
                max="500"
                value={site.housingAge}
                onChange={(event) => updateSite({ housingAge: event.target.value })}
              />
            </label>
            <label className="field">
              Usage
              <select
                required
                value={site.usage}
                onChange={(event) => updateSite({ usage: event.target.value })}
              >
                <option value="" disabled>
                  À préciser
                </option>
                <option value="logement">Logement</option>
                <option value="local_professionnel">Local professionnel</option>
              </select>
            </label>
            <label className="field">
              Étage (0 = rez-de-chaussée)
              <input
                type="number"
                required
                min="0"
                max="60"
                value={site.floor}
                onChange={(event) => updateSite({ floor: event.target.value })}
              />
            </label>
            <label className="checkbox">
              <input
                type="checkbox"
                checked={site.hasElevator}
                onChange={(event) => updateSite({ hasElevator: event.target.checked })}
              />
              Ascenseur
            </label>
            <label className="checkbox">
              <input
                type="checkbox"
                checked={site.isCityCenter}
                onChange={(event) => updateSite({ isCityCenter: event.target.checked })}
              />
              Hyper-centre piéton ou zone ABF
            </label>
          </fieldset>

          {lines.map((line, index) => (
            <QuoteLine
              key={line.id}
              line={line}
              number={index + 1}
              onChange={(changes) => updateLine(line.id, changes)}
              onRemove={lines.length > 1 ? () => removeLine(line.id) : undefined}
            />
          ))}

          <div className="button-row">
            <button
              type="button"
              className="button button-secondary"
              disabled={lines.length >= MAX_LINES}
              onClick={addLine}
            >
              Ajouter un produit
            </button>
            <button type="submit" className="button">
              Calculer le pré-devis
            </button>
          </div>
        </fieldset>
      </form>

      {isLoading && <Loading text="Calcul du pré-devis…" />}
      {preview.status === 'error' && (
        <ErrorMessage error={preview.error} onRetry={fetchPreview} />
      )}
      {preview.status === 'success' && (
        <QuotePreview
          quote={preview.quote}
          isValidated={isValidated}
          onValidate={() => setIsValidated(true)}
        />
      )}
    </section>
  )
}

export default Quote
