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
      <h2>Pré-devis pour {quote.client}</h2>
      <p className={`quote-status ${isValidated ? 'quote-validated' : ''}`} role="status">
        {isValidated ? 'Validé par Bruno' : 'Brouillon à valider par Bruno'}
      </p>

      {quote.avertissements.length > 0 && (
        <div className="quote-warnings">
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
                  {line.designation}
                  <small>
                    {line.ref_produit} · pose {formatDecimal(line.heures_pose)} h
                    {line.majoration_pose_pct > 0 &&
                      ` (majorée de ${formatDecimal(line.majoration_pose_pct)} %)`}
                  </small>
                </th>
                <td>{line.quantite}</td>
                <td>{formatPrice(line.fourniture_ht)}</td>
                <td>{formatPrice(line.pose_ht)}</td>
                <td>{formatPrice(line.total_ht)}</td>
                <td>
                  {formatPrice(line.montant_tva)}
                  <small>{formatDecimal(line.taux_tva_pct)} %</small>
                </td>
                <td>{formatPrice(line.total_ttc)}</td>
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

        <div className="quote-actions">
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
