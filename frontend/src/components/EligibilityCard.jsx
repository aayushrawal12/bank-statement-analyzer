import { Card } from './ui'
import { dateText, money, pct } from '../lib/format'

function Row({ label, value }) {
  return (
    <div className="flex justify-between py-1.5 text-sm">
      <span className="text-slate-500">{label}</span>
      <span className="font-medium text-slate-800">{value}</span>
    </div>
  )
}

export default function EligibilityCard({ eligibility: e }) {
  return (
    <Card title="Loan eligibility (estimate)">
      <div className={`mb-4 rounded-lg px-4 py-3 ${e.eligible ? 'bg-emerald-50 text-emerald-800' : 'bg-amber-50 text-amber-800'}`}>
        <p className="font-semibold">{e.eligible ? 'Likely eligible' : 'Not eligible right now'}</p>
        {e.reasons.length > 0 && (
          <ul className="mt-1 list-inside list-disc text-sm">
            {e.reasons.map((r) => <li key={r}>{r}</li>)}
          </ul>
        )}
      </div>

      <div className="divide-y divide-slate-100">
        <Row label="Monthly income" value={money(e.monthly_income)} />
        <Row label="Existing EMIs" value={money(e.existing_emi_total)} />
        <Row label="Current FOIR" value={pct(e.current_foir)} />
        <Row label="Allowed FOIR" value={pct(e.foir)} />
        <Row label="Max new EMI" value={money(e.max_new_emi)} />
        <Row label="Indicative loan" value={money(e.indicative_loan_amount)} />
      </div>

      {e.existing_emis.length > 0 && (
        <div className="mt-4">
          <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">Running EMIs found</p>
          {e.existing_emis.map((emi) => (
            <div key={emi.lender} className="mb-2 rounded-lg bg-slate-50 px-3 py-2 text-sm">
              <div className="flex justify-between font-medium"><span>{emi.lender}</span><span>{money(emi.monthly_emi)}</span></div>
              <p className="text-xs text-slate-400">Paid in {emi.months_seen} months · last {dateText(emi.last_paid)}</p>
            </div>
          ))}
        </div>
      )}

      <p className="mt-4 text-xs leading-relaxed text-slate-400">
        FOIR = share of monthly income going to EMIs. Indicative loan assumes {Math.round(e.assumptions.annual_rate * 100)}% p.a.
        over {e.assumptions.tenure_months} months. Example rules for illustration, not a real lending decision.
      </p>
    </Card>
  )
}
