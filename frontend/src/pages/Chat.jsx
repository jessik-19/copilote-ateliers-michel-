import { useEffect, useRef, useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { apiFetch } from '../api/client.js'
import { ErrorMessage, Loading } from '../components/RequestStates.jsx'
import { QUESTION_MAX_LENGTH, QUESTION_MIN_LENGTH } from '../utils/question.js'
import './Chat.css'

const EXAMPLE_QUESTIONS = [
  'Quel fournisseur a un accord actif ?',
  'Quelle TVA pour une baie alu dans une maison de 1978 ?',
]

// Les champs `trouve`, `reponse` et `sources` sont ceux renvoyés par POST /ask.
function Answer({ answer }) {
  // Sans source dans le référentiel, on le dit clairement au lieu d'afficher une réponse.
  if (!answer.trouve) {
    return (
      <div className="answer answer-missing">
        <strong>Information absente du référentiel</strong>
        {answer.reponse && <p>{answer.reponse}</p>}
      </div>
    )
  }
  return (
    <div className="answer">
      <p>{answer.reponse}</p>
      {answer.sources.length > 0 ? (
        <>
          <h3>Sources</h3>
          <ul>
            {answer.sources.map((source) => (
              <li key={`${source.code}-${source.reference}`}>
                <strong>{source.code}</strong> : {source.libelle}
                {source.reference && ` (${source.reference})`}
              </li>
            ))}
          </ul>
        </>
      ) : (
        <p className="no-source">Aucune source fournie : réponse à vérifier.</p>
      )}
    </div>
  )
}

function Chat() {
  const [question, setQuestion] = useState('')
  const [exchanges, setExchanges] = useState([])
  const bottomRef = useRef(null)
  const hasAskedInitialQuestion = useRef(false)
  const location = useLocation()
  const navigate = useNavigate()
  const initialQuestion = location.state?.question

  const isPending = exchanges.some((exchange) => exchange.status === 'loading')
  const isValid = question.trim().length >= QUESTION_MIN_LENGTH

  // Garde le dernier échange visible à l'écran.
  useEffect(() => {
    if (exchanges.length > 0) bottomRef.current?.scrollIntoView({ block: 'nearest' })
  }, [exchanges])

  function updateExchange(id, changes) {
    setExchanges((list) =>
      list.map((exchange) => (exchange.id === id ? { ...exchange, ...changes } : exchange)),
    )
  }

  async function fetchAnswer(id, text) {
    try {
      const answer = await apiFetch('/ask', { method: 'POST', body: { question: text } })
      updateExchange(id, { status: 'success', answer })
    } catch (error) {
      updateExchange(id, { status: 'error', error })
    }
  }

  function askQuestion(text) {
    const id = crypto.randomUUID()
    setExchanges((list) => [...list, { id, question: text, status: 'loading' }])
    fetchAnswer(id, text)
  }

  // Pose la question tapée sur le tableau de bord, puis l'efface de l'historique
  // pour ne pas la reposer quand la page est rechargée.
  useEffect(() => {
    if (!initialQuestion || hasAskedInitialQuestion.current) return
    hasAskedInitialQuestion.current = true
    askQuestion(initialQuestion)
    navigate('/question', { replace: true, state: null })
  })

  // Relance la même question sans créer un nouvel échange.
  function retryExchange({ id, question: text }) {
    updateExchange(id, { status: 'loading' })
    fetchAnswer(id, text)
  }

  function handleSubmit(event) {
    event.preventDefault()
    if (!isValid || isPending) return
    askQuestion(question.trim())
    setQuestion('')
  }

  return (
    <section>
      <h1>Référentiel</h1>
      <p>TVA, règles RGE, accords fournisseurs : chaque réponse cite sa source.</p>

      {exchanges.length === 0 && (
        <div className="examples">
          {EXAMPLE_QUESTIONS.map((example) => (
            <button
              key={example}
              type="button"
              className="button button-secondary"
              onClick={() => askQuestion(example)}
            >
              {example}
            </button>
          ))}
        </div>
      )}

      <div className="panel">
        <h2>Poser une question</h2>
        <div aria-live="polite">
          {exchanges.map((exchange) => (
            <article key={exchange.id} className="exchange">
              <p className="question">{exchange.question}</p>
              {exchange.status === 'loading' && <Loading text="Recherche dans le référentiel…" />}
              {exchange.status === 'error' && (
                <ErrorMessage
                  error={exchange.error}
                  onRetry={isPending ? undefined : () => retryExchange(exchange)}
                />
              )}
              {exchange.status === 'success' && <Answer answer={exchange.answer} />}
            </article>
          ))}
        </div>

        <form className="question-form" onSubmit={handleSubmit}>
          <label htmlFor="question">Votre question</label>
          <div>
            <input
              id="question"
              className="text-input"
              value={question}
              maxLength={QUESTION_MAX_LENGTH}
              autoComplete="off"
              onChange={(event) => setQuestion(event.target.value)}
            />
            <button type="submit" className="button" disabled={!isValid || isPending}>
              Envoyer
            </button>
          </div>
        </form>
      </div>
      <div ref={bottomRef} />
    </section>
  )
}

export default Chat
