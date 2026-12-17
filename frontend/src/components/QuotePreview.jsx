import ProductSketch from './ProductSketch.jsx'
import { formatDecimal, formatPrice } from '../utils/format.js'

// Retire les doublons : deux lignes peuvent partager la même mention ou la même source.
function uniqueBy(items, getKey) {
  return [...new Map(items.map((item) => [getKey(item), item])).values()]
}

// Aperçu du pré-devis. Tous les montants viennent de POST /quotes/preview, aucun n'est calculé ici.
function QuotePreview({ quote, isValidated, onValidate }) {
  const mentions = uniqueBy(
    quote.lignes.flatMap((line) => line.mentions_obligatoires),
    (mention) => mention,
  )
  const sources = uniqueBy(
    quote.lignes.flatMap((line) => line.sources),
    (source) => source.code,
  )

  return (
    <article className="quote-preview">
      <div className="quote-header">
        <h2>Pré-devis pour {quote.client}</h2>
        {/* Le statut devient un coup de tampon quand Bruno valide. */}
        <p className={isValidated ? 'quote-stamp' : 'quote-status'} role="status">
          {isValidated ? 'Validé par Bruno' : 'Brouillon à valider par Bruno'}
        </p>
      </div>

      {/* Avertissements pour Bruno : ils ne sont pas imprimés sur la feuille du client. */}
      {quote.avertissements.length > 0 && (
        <div className="quote-warnings no-print">
          <strong>À vérifier avant de valider</strong>
          <ul>
            {quote.avertissements.map((warning) => (
              <li key={warning}>{warning}</li>
            ))}
          </ul>
        </div>
      )}

      <div className="quote-table">
        <table>
          <thead>
            <tr>
              <th scope="col">Produit</th>
              <th scope="col">Qté</th>
              <th scope="col">Fourniture HT</th>
              <th scope="col">Pose HT</th>
              <th scope="col">Total HT</th>
              <th scope="col">TVA</th>
              <th scope="col">Total TTC</th>
            </tr>
          </thead>
          <tbody>
            {quote.lignes.map((line, index) => (
              <tr key={`${line.ref_produit}-${index}`}>
                <th scope="row">
                  <div className="quote-product">
                    <ProductSketch productRef={line.ref_produit} />
                    <div>
                      {line.designation}
                      <small>
                        {line.ref_produit} · pose {formatDecimal(line.heures_pose)} h
                        {line.majoration_pose_pct > 0 &&
                          ` (majorée de ${formatDecimal(line.majoration_pose_pct)} %)`}
                      </small>
                    </div>
                  </div>
                </th>
                <td data-label="Quantité">{line.quantite}</td>
                <td data-label="Fourniture HT">{formatPrice(line.fourniture_ht)}</td>
                <td data-label="Pose HT">{formatPrice(line.pose_ht)}</td>
                <td data-label="Total HT">{formatPrice(line.total_ht)}</td>
                <td data-label="TVA">
                  <div>
                    {formatPrice(line.montant_tva)}
                    <small>{formatDecimal(line.taux_tva_pct)} %</small>
                  </div>
                </td>
                <td data-label="Total TTC">{formatPrice(line.total_ttc)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <dl className="quote-totals">
        <dt>Total HT</dt>
        <dd>{formatPrice(quote.total_ht)}</dd>
        <dt>TVA</dt>
        <dd>{formatPrice(quote.total_tva)}</dd>
        <dt>Total TTC</dt>
        <dd>{formatPrice(quote.total_ttc)}</dd>
      </dl>

      <h3>Mentions obligatoires</h3>
      <ul>
        {mentions.map((mention) => (
          <li key={mention}>{mention}</li>
        ))}
      </ul>

      {/* Informations pour Bruno : elles ne sont pas imprimées. */}
      <div className="no-print">
        <details>
          <summary>Sources et hypothèses du calcul</summary>
          <ul>
            {sources.map((source) => (
              <li key={source.code}>
                <strong>{source.code}</strong> : {source.libelle}
                {source.reference && ` (${source.reference})`}
              </li>
            ))}
          </ul>
          <ul>
            {quote.hypotheses.map((assumption) => (
              <li key={assumption}>{assumption}</li>
            ))}
          </ul>
        </details>

        <div className="button-row">
          <button type="button" className="button" disabled={isValidated} onClick={onValidate}>
            Valider
          </button>
          <button
            type="button"
            className="button button-secondary"
            disabled={!isValidated}
            onClick={() => window.print()}
          >
            Imprimer
          </button>
        </div>
        <p className="quote-hint">
          {isValidated
            ? 'Rien n’est envoyé au client ni enregistré : imprimez le pré-devis pour le garder.'
            : 'L’impression est possible après validation. Rien n’est envoyé au client.'}
        </p>
      </div>
    </article>
  )
}

export default QuotePreview
