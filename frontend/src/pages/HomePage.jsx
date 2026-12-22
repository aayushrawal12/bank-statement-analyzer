import { useEffect, useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Button, Card, ErrorBox } from '../components/ui'
import { api } from '../lib/api'
import { useAuth } from '../lib/useAuth'

const MAX_BYTES = 2 * 1024 * 1024

export default function HomePage() {
  const { loggedIn } = useAuth()
  const navigate = useNavigate()
  const [samples, setSamples] = useState([])
  const [file, setFile] = useState(null)
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState('')
  const inputRef = useRef(null)

  useEffect(() => {
    api('/api/samples').then(setSamples).catch((e) => setError(e.message))
  }, [])

  function pickFile(f) {
    setError('')
    if (!f) return
    if (!/\.(csv|xlsx?|XLSX?|CSV)$/.test(f.name)) return setError('Please choose a .csv, .xls or .xlsx file.')
    if (f.size > MAX_BYTES) return setError('File is larger than 2 MB.')
    setFile(f)
  }

  async function upload() {
    const form = new FormData()
    form.append('file', file)
    setUploading(true)
    setError('')
    try {
      const result = await api('/api/analyses', { method: 'POST', form })
      navigate(`/analyses/${result.id}`, { state: { result } })
    } catch (e) {
      setError(e.message)
    } finally {
      setUploading(false)
    }
  }

  return (
    <div className="space-y-8">
      <div className="max-w-2xl">
        <h1 className="text-3xl font-bold text-slate-900">Understand a bank statement in seconds</h1>
        <p className="mt-3 text-slate-600">
          Upload a statement and get every transaction categorised, monthly income vs spend, existing EMIs,
          and an estimate of how much more EMI the person can afford — the way lenders look at it.
        </p>
      </div>

      <ErrorBox message={error} />

      <div className="grid gap-6 md:grid-cols-2">
        <Card title="Try a sample statement">
          <p className="mb-4 text-sm text-slate-500">Synthetic statements — no login needed.</p>
          <div className="space-y-2">
            {samples.map((s) => (
              <Link key={s.id} to={`/samples/${s.id}`}
                className="flex items-center justify-between rounded-lg border border-slate-200 px-4 py-3 hover:border-teal-600 hover:bg-teal-50">
                <span className="font-medium text-slate-800">{s.title}</span>
                <span className="text-xs text-slate-400">{s.file_name.split('_')[0].toUpperCase()} format →</span>
              </Link>
            ))}
            {!samples.length && !error && <p className="text-sm text-slate-400">Loading samples…</p>}
          </div>
        </Card>

        <Card title="Analyse your own statement">
          {!loggedIn ? (
            <div className="text-sm text-slate-600">
              <p className="mb-4">Log in to upload a statement and save the result.</p>
              <div className="flex gap-2">
                <Link to="/login"><Button>Log in</Button></Link>
                <Link to="/signup"><Button variant="secondary">Sign up</Button></Link>
              </div>
            </div>
          ) : (
            <div>
              <div
                onClick={() => inputRef.current?.click()}
                onDragOver={(e) => e.preventDefault()}
                onDrop={(e) => { e.preventDefault(); pickFile(e.dataTransfer.files[0]) }}
                className="cursor-pointer rounded-lg border-2 border-dashed border-slate-300 px-4 py-8 text-center hover:border-teal-600"
              >
                <p className="font-medium text-slate-700">{file ? file.name : 'Drop a file here or click to choose'}</p>
                <p className="mt-1 text-xs text-slate-400">CSV or Excel export from net banking (HDFC, ICICI, SBI or others) · max 2 MB</p>
                <input ref={inputRef} type="file" accept=".csv,.xls,.xlsx" className="hidden"
                  onChange={(e) => pickFile(e.target.files[0])} />
              </div>
              <Button className="mt-4 w-full" disabled={!file || uploading} onClick={upload}>
                {uploading ? 'Analysing… (can take ~10 s)' : 'Analyse statement'}
              </Button>
              <p className="mt-3 text-xs text-slate-400">
                The file is never stored — only the result. Account numbers and UPI IDs are masked before anything is sent to the AI model.
              </p>
            </div>
          )}
        </Card>
      </div>
    </div>
  )
}
