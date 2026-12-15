import { BrowserRouter, Route, Routes } from 'react-router-dom'
import Layout from './components/Layout.jsx'
import Alerts from './pages/Alerts.jsx'
import MorningBrief from './pages/MorningBrief.jsx'
import Chat from './pages/Chat.jsx'
import Dashboard from './pages/Dashboard.jsx'
import Quote from './pages/Quote.jsx'

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<Layout />}>
          <Route path="/" element={<Dashboard />} />
          <Route path="/question" element={<Chat />} />
          <Route path="/pre-devis" element={<Quote />} />
          <Route path="/alertes" element={<Alerts />} />
          <Route path="/brief" element={<MorningBrief />} />
          <Route path="*" element={<p>Page introuvable.</p>} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}

export default App
