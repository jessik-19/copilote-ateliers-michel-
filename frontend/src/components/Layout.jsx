import { NavLink, Outlet } from 'react-router-dom'
import ApiStatus from './ApiStatus.jsx'

const NAV_LINKS = [
  { to: '/', label: 'Tableau de bord' },
  { to: '/question', label: 'Question' },
  { to: '/pre-devis', label: 'Pré-devis' },
  { to: '/alertes', label: 'Alertes' },
  { to: '/brief', label: 'Brief du matin' },
]

function Layout() {
  return (
    <div className="app">
      <header className="header">
        <span className="brand">Copilote des Ateliers Michel</span>
        <nav className="nav">
          {NAV_LINKS.map((link) => (
            <NavLink key={link.to} to={link.to} end={link.to === '/'}>
              {link.label}
            </NavLink>
          ))}
        </nav>
        <ApiStatus />
      </header>
      <main className="content">
        <Outlet />
      </main>
    </div>
  )
}

export default Layout
