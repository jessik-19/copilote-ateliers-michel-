import { Link, NavLink, Outlet } from 'react-router-dom'
import ApiStatus from './ApiStatus.jsx'
import './Layout.css'

const NAV_LINKS = [
  { to: '/', label: 'Tableau de bord' },
  { to: '/pre-devis', label: 'Pré-devis' },
  { to: '/question', label: 'Référentiel' },
  { to: '/alertes', label: 'Alertes' },
  { to: '/brief', label: 'Brief du matin' },
]

// Deux pièces assemblées en queue d'aronde.
function BrandMark() {
  return (
    <svg className="brand-mark" viewBox="0 0 38 38" aria-hidden="true">
      <path d="M2 2h34v13H25l3 10H10l3-10H2z" />
      <path d="M2 18h8l-3.5 10h25L28 18h8v18H2z" opacity=".62" />
    </svg>
  )
}

function Layout() {
  return (
    <div className="app">
      <header className="header no-print">
        <span className="brand">
          <BrandMark />
          Ateliers Michel
        </span>
        <nav className="nav">
          {NAV_LINKS.map((link) => (
            <NavLink key={link.to} to={link.to} end={link.to === '/'}>
              {link.label}
            </NavLink>
          ))}
        </nav>
        <ApiStatus />
        <Link className="button header-action" to="/pre-devis">
          Nouveau pré-devis
        </Link>
      </header>
      <div className="ruler no-print" aria-hidden="true" />
      <main className="content">
        <Outlet />
      </main>
    </div>
  )
}

export default Layout
