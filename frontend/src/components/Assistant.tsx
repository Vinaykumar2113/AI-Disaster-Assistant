import { useState, type FormEvent } from 'react'
import { api, errorText } from '../api'

export default function Assistant() {
  const [answer, setAnswer] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function ask(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const message = new FormData(event.currentTarget).get('message')
    setBusy(true)
    setError('')
    try {
      setAnswer((await api<{ answer: string }>('/ai/chat', 'POST', { message })).answer)
    } catch (e) {
      setError(errorText(e))
    } finally {
      setBusy(false)
    }
  }

  return (
    <section>
      <h2>Safety assistant</h2>
      <form onSubmit={ask}>
        <label>
          What is happening?
          <input name="message" maxLength={1000} placeholder="Water is rising on my street" required />
        </label>
        <button disabled={busy}>{busy ? 'Asking…' : 'Get safety steps'}</button>
      </form>
      {error && <p className="error" role="alert">{error}</p>}
      {answer && <p className="answer" aria-live="polite">{answer}</p>}
    </section>
  )
}
