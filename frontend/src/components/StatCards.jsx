import { money } from '../lib/format'

export default function StatCards({ summary }) {
  const months = summary.monthly.length || 1
  const avgSpend = summary.monthly.reduce((s, m) => s + m.spend, 0) / months
  const e = summary.eligibility
  const stats = [
    { label: 'Monthly income', value: money(e.monthly_income), note: e.income_type === 'salaried' ? 'Salary (median)' : 'Irregular income (median)' },
    { label: 'Avg monthly spend', value: money(avgSpend), note: 'Excludes transfers, investments, card bills' },
    { label: 'Existing EMIs', value: money(e.existing_emi_total), note: `${e.existing_emis.length} running loan(s)` },
    { label: 'Max new EMI', value: money(e.max_new_emi), note: `≈ ${money(e.indicative_loan_amount)} loan` },
  ]
  return (
    <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
      {stats.map((s) => (
        <div key={s.label} className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <p className="text-xs uppercase tracking-wide text-slate-500">{s.label}</p>
          <p className="mt-1 text-2xl font-semibold text-slate-900">{s.value}</p>
          <p className="mt-1 text-xs text-slate-400">{s.note}</p>
        </div>
      ))}
    </div>
  )
}
