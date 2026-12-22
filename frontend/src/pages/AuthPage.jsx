import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Button, Card, ErrorBox } from '../components/ui'
import { api, setTokens } from '../lib/api'

export default function AuthPage({ mode }) {
  const isSignup = mode === 'signup'
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function submit(e) {
    e.preventDefault()
    if (password.length < 8) return setError('Password must be at least 8 characters.')
    setBusy(true)
    setError('')
    try {
      const tokens = await api(`/api/auth/${isSignup ? 'signup' : 'login'}`, { method: 'POST', body: { email, password } })
      setTokens(tokens)
      navigate('/')
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="mx-auto max-w-sm">
      <Card title={isSignup ? 'Create an account' : 'Log in'}>
        <form onSubmit={submit} className="space-y-4">
          <ErrorBox message={error} />
          <label className="block text-sm">
            <span className="text-slate-600">Email</span>
            <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="email"
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 focus:border-teal-600 focus:outline-none" />
          </label>
          <label className="block text-sm">
            <span className="text-slate-600">Password</span>
            <input type="password" required value={password} onChange={(e) => setPassword(e.target.value)}
              autoComplete={isSignup ? 'new-password' : 'current-password'}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 focus:border-teal-600 focus:outline-none" />
            {isSignup && <span className="text-xs text-slate-400">At least 8 characters</span>}
          </label>
          <Button type="submit" className="w-full" disabled={busy}>
            {busy ? 'Please wait…' : isSignup ? 'Sign up' : 'Log in'}
          </Button>
          <p className="text-center text-sm text-slate-500">
            {isSignup ? 'Already have an account? ' : 'New here? '}
            <Link to={isSignup ? '/login' : '/signup'} className="text-teal-700 underline">{isSignup ? 'Log in' : 'Sign up'}</Link>
          </p>
        </form>
      </Card>
    </div>
  )
}
