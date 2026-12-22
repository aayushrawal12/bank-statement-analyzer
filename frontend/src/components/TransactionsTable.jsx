import { useMemo, useState } from 'react'
import { Card } from './ui'
import { dateText, label, money } from '../lib/format'

const CATEGORIES_BY_DIRECTION = {
  debit: ['EMI_LOAN', 'CREDIT_CARD_BILL', 'RENT', 'FOOD_DINING', 'GROCERIES', 'SHOPPING', 'TRAVEL_TRANSPORT', 'UTILITIES_BILLS',
    'ENTERTAINMENT', 'HEALTH', 'EDUCATION', 'INVESTMENTS', 'INSURANCE', 'CASH_WITHDRAWAL', 'FEES_CHARGES', 'BOUNCE_PENALTY', 'TRANSFER', 'OTHER'],
  credit: ['SALARY', 'OTHER_INCOME', 'REFUND', 'TRANSFER', 'OTHER'],
}
const SOURCE_BADGE = { rules: 'bg-slate-100 text-slate-600', cache: 'bg-sky-50 text-sky-700', llm: 'bg-violet-50 text-violet-700',
  fallback: 'bg-amber-50 text-amber-700', user: 'bg-emerald-50 text-emerald-700' }
const PAGE = 25

export default function TransactionsTable({ transactions, editable, onChangeCategory }) {
  const [query, setQuery] = useState('')
  const [category, setCategory] = useState('')
  const [page, setPage] = useState(0)
  const [applyToMerchant, setApplyToMerchant] = useState(true)

  // keep the original index: the API identifies a transaction by its position
  const rows = useMemo(() => {
    const q = query.trim().toLowerCase()
    return transactions
      .map((t, index) => ({ ...t, index }))
      .filter((t) => (!category || t.category === category) && (!q || t.description.toLowerCase().includes(q)))
      .reverse() // newest first
  }, [transactions, query, category])

  const categories = [...new Set(transactions.map((t) => t.category))].sort()
  const pages = Math.max(1, Math.ceil(rows.length / PAGE))
  const visible = rows.slice(page * PAGE, page * PAGE + PAGE)

  return (
    <Card title={`Transactions (${rows.length})`}>
      <div className="mb-4 flex flex-wrap gap-2">
        <input value={query} onChange={(e) => { setQuery(e.target.value); setPage(0) }} placeholder="Search description…"
          className="min-w-48 flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-teal-600 focus:outline-none" />
        <select value={category} onChange={(e) => { setCategory(e.target.value); setPage(0) }}
          className="rounded-lg border border-slate-300 px-3 py-2 text-sm">
          <option value="">All categories</option>
          {categories.map((c) => <option key={c} value={c}>{label(c)}</option>)}
        </select>
      </div>
      {editable ? (
        <label className="mb-3 flex items-center gap-2 text-xs text-slate-500">
          <input type="checkbox" checked={applyToMerchant} onChange={(e) => setApplyToMerchant(e.target.checked)} />
          When I change a category, apply it to every transaction from the same merchant
        </label>
      ) : (
        <p className="mb-3 text-xs text-slate-400">Log in and upload a statement to correct categories.</p>
      )}

      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-slate-200 text-left text-xs uppercase tracking-wide text-slate-500">
              <th className="py-2 pr-3">Date</th>
              <th className="py-2 pr-3">Description</th>
              <th className="py-2 pr-3">Category</th>
              <th className="py-2 text-right">Amount</th>
            </tr>
          </thead>
          <tbody>
            {visible.map((t) => (
              <tr key={t.index} className="border-b border-slate-100">
                <td className="whitespace-nowrap py-2 pr-3 text-slate-500">{dateText(t.date)}</td>
                <td className="max-w-md truncate py-2 pr-3" title={t.description}>{t.description}</td>
                <td className="whitespace-nowrap py-2 pr-3">
                  {editable ? (
                    <select value={t.category} onChange={(e) => onChangeCategory(t.index, e.target.value, applyToMerchant)}
                      className="rounded border border-slate-200 px-1 py-0.5 text-xs">
                      {CATEGORIES_BY_DIRECTION[t.direction].map((c) => <option key={c} value={c}>{label(c)}</option>)}
                    </select>
                  ) : (
                    <span className="text-xs">{label(t.category)}</span>
                  )}
                  <span className={`ml-2 rounded px-1.5 py-0.5 text-[10px] ${SOURCE_BADGE[t.source] || ''}`}>{t.source === 'llm' ? 'AI' : t.source}</span>
                </td>
                <td className={`whitespace-nowrap py-2 text-right font-medium ${t.direction === 'credit' ? 'text-emerald-700' : 'text-slate-800'}`}>
                  {t.direction === 'credit' ? '+' : '−'}{money(t.amount)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {pages > 1 && (
        <div className="mt-4 flex items-center justify-end gap-3 text-sm">
          <button disabled={page === 0} onClick={() => setPage((p) => p - 1)} className="text-teal-700 disabled:text-slate-300">← Prev</button>
          <span className="text-slate-500">Page {page + 1} of {pages}</span>
          <button disabled={page >= pages - 1} onClick={() => setPage((p) => p + 1)} className="text-teal-700 disabled:text-slate-300">Next →</button>
        </div>
      )}
    </Card>
  )
}
