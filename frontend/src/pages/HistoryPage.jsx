import { useEffect, useState } from 'react'
import { Link, Navigate } from 'react-router-dom'
import { Card, ErrorBox, Spinner } from '../components/ui'
import { api } from '../lib/api'
import { dateText } from '../lib/format'
import { useAuth } from '../lib/useAuth'

export default function HistoryPage() {
  const { loggedIn } = useAuth()
  const [items, setItems] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    if (loggedIn) api('/api/analyses').then(setItems).catch((e) => setError(e.message))
  }, [loggedIn])

  async function remove(id) {
    if (!window.confirm('Delete this analysis?')) return
    try {
      await api(`/api/analyses/${id}`, { method: 'DELETE' })
      setItems((list) => list.filter((a) => a.id !== id))
    } catch (e) {
      setError(e.message)
    }
  }

  if (!loggedIn) return <Navigate to="/login" replace />
  if (error) return <ErrorBox message={error} />
  if (!items) return <Spinner />

  return (
    <Card title="My analyses">
      {!items.length ? (
        <p className="text-sm text-slate-500">Nothing yet. <Link to="/" className="text-teal-700 underline">Analyse a statement</Link></p>
      ) : (
        <ul className="divide-y divide-slate-100">
          {items.map((a) => (
            <li key={a.id} className="flex items-center justify-between py-3">
              <Link to={`/analyses/${a.id}`} className="hover:text-teal-700">
                <span className="font-medium">{a.file_name}</span>
                <span className="ml-3 text-xs text-slate-400">{a.bank} · {a.months} months · {dateText(a.created_at.slice(0, 10))}</span>
              </Link>
              <div className="flex items-center gap-4">
                <span className={`rounded-full px-2 py-0.5 text-xs ${a.eligible ? 'bg-emerald-50 text-emerald-700' : 'bg-amber-50 text-amber-700'}`}>
                  {a.eligible ? 'Eligible' : 'Not eligible'}
                </span>
                <button onClick={() => remove(a.id)} className="text-xs text-slate-400 hover:text-red-600">Delete</button>
              </div>
            </li>
          ))}
        </ul>
      )}
    </Card>
  )
}
