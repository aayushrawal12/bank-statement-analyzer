import { useEffect, useState } from 'react'
import { Link, useLocation, useParams } from 'react-router-dom'
import CategoryChart from '../components/CategoryChart'
import EligibilityCard from '../components/EligibilityCard'
import MonthlyChart from '../components/MonthlyChart'
import StatCards from '../components/StatCards'
import TransactionsTable from '../components/TransactionsTable'
import { ErrorBox, Spinner } from '../components/ui'
import { api } from '../lib/api'
import { dateText } from '../lib/format'

// One page for both a built-in sample (read-only) and a saved analysis (categories editable).
export default function AnalysisPage() {
  const { sampleId, analysisId } = useParams()
  const location = useLocation()
  const [data, setData] = useState(location.state?.result ?? null) // just uploaded: no refetch needed
  const [error, setError] = useState('')
  const editable = Boolean(analysisId)
  const path = sampleId ? `/api/samples/${sampleId}` : `/api/analyses/${analysisId}`

  const [attempt, setAttempt] = useState(0) // bump to retry
  const matches = (d) => d && (d.id === sampleId || String(d.id) === analysisId)
  const initial = location.state?.result

  useEffect(() => {
    if (attempt === 0 && matches(initial)) return // just uploaded: we already have the result
    let cancelled = false
    api(path)
      .then((d) => !cancelled && (setData(d), setError('')))
      .catch((e) => !cancelled && setError(e.message))
    return () => { cancelled = true } // ignore late responses after navigating away
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [path, attempt])

  async function changeCategory(index, category, applyToMerchant) {
    try {
      const body = { category, apply_to_merchant: applyToMerchant }
      setData(await api(`/api/analyses/${analysisId}/transactions/${index}`, { method: 'PATCH', body }))
    } catch (e) {
      setError(e.message)
    }
  }

  if (error && !matches(data)) return <ErrorBox message={error} onRetry={() => setAttempt((n) => n + 1)} />
  if (!data || !matches(data)) return <Spinner text="Analysing statement… the first load can take a few seconds" />

  const { summary } = data
  const by = data.categorised_by
  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-2">
        <div>
          <Link to="/" className="text-sm text-teal-700">← Back</Link>
          <h1 className="mt-1 text-2xl font-bold text-slate-900">{data.title || data.file_name}</h1>
          <p className="text-sm text-slate-500">
            {data.bank} format · {dateText(summary.period.from)} – {dateText(summary.period.to)} · {summary.totals.transactions} transactions
          </p>
        </div>
        <p className="text-xs text-slate-400">
          Categorised by rules: {by.rules} · cache: {by.cache} · AI: {by.llm} · fallback: {by.fallback}
        </p>
      </div>
      <ErrorBox message={error} />
      <StatCards summary={summary} />
      <div className="grid gap-6 lg:grid-cols-3">
        <div className="space-y-6 lg:col-span-2">
          <MonthlyChart monthly={summary.monthly} />
          <CategoryChart spend={summary.spend_by_category} />
        </div>
        <EligibilityCard eligibility={summary.eligibility} />
      </div>
      <TransactionsTable transactions={data.transactions} editable={editable} onChangeCategory={changeCategory} />
    </div>
  )
}
