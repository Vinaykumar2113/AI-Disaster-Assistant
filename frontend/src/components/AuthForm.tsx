import { useState, type FormEvent } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api, errorText, setToken } from '../api'

export default function AuthForm({ isNew }: { isNew: boolean }) {
  const navigate = useNavigate()
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = Object.fromEntries(new FormData(event.currentTarget)) as Record<string, string>
    setBusy(true)
    setError('')
    try {
      const { access_token } = isNew
        ? await api<{ access_token: string }>('/register', 'POST', {
            ...form,
            phone_number: form.phone_number || null,
          })
        : await api<{ access_token: string }>(
            '/login',
            'POST',
            new URLSearchParams({ username: form.email, password: form.password }),
          )
      setToken(access_token)
      navigate('/dashboard')
    } catch (e) {
      setError(errorText(e))
      setBusy(false)
    }
  }

  return (
    <main className="auth">
      <h1>{isNew ? 'Create an account' : 'Log in'}</h1>
      <form onSubmit={submit}>
        {isNew && (
          <label>
            Full name
            <input name="full_name" autoComplete="name" maxLength={100} required />
          </label>
        )}
        <label>
          Email
          <input name="email" type="email" autoComplete="email" required />
        </label>
        {isNew && (
          <label>
            Phone (optional)
            <input name="phone_number" type="tel" autoComplete="tel" maxLength={20} />
          </label>
        )}
        <label>
          Password
          <input
            name="password"
            type="password"
            minLength={isNew ? 8 : undefined}
            autoComplete={isNew ? 'new-password' : 'current-password'}
            required
          />
          {isNew && <small>At least 8 characters</small>}
        </label>
        {error && <p className="error" role="alert">{error}</p>}
        <button disabled={busy}>{isNew ? 'Register' : 'Log in'}</button>
      </form>
      <p>
        {isNew ? <Link to="/login">I already have an account</Link> : <Link to="/register">Create an account</Link>}
        {' · '}
        <Link to="/">Home</Link>
      </p>
    </main>
  )
}
