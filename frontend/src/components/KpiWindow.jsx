import { Fragment } from 'react'
import './KpiWindow.css'

// Les indicateurs sont affichés dans les vitrages d'une fenêtre à deux battants.
// `sashes` contient deux battants, et chaque battant deux indicateurs { label, value }.
function KpiWindow({ sashes }) {
  return (
    <div className="window">
      {sashes.map((panes) => (
        <div key={panes[0].label} className="window-sash">
          <span className="window-rail" aria-hidden="true" />
          {panes.map((pane) => (
            <Fragment key={pane.label}>
              <div className="window-pane">
                <h2>{pane.label}</h2>
                <p className="kpi-value">{pane.value}</p>
              </div>
              <span className="window-rail" aria-hidden="true" />
            </Fragment>
          ))}
        </div>
      ))}
      <span className="window-handle" aria-hidden="true" />
    </div>
  )
}

export default KpiWindow
