"""Turn categorised transactions into a summary and a loan-eligibility estimate.

The eligibility rules here are simple, public lending concepts (FOIR, existing EMIs),
with our own example thresholds. They are illustrative, not any lender's real policy.
"""
from collections import defaultdict
from statistics import median

from .categories import INCOME_CATEGORIES, NON_SPEND_CATEGORIES

# FOIR = Fixed Obligation to Income Ratio: max share of monthly income that may go to EMIs.
FOIR_SLABS = [  # (monthly income at least, allowed FOIR)
    (100_000, 0.60),
    (50_000, 0.55),
    (25_000, 0.50),
    (0, 0.40),
]
MIN_MONTHLY_INCOME = 15_000
IRREGULAR_INCOME_FOIR_CAP = 0.40  # income that isn't a fixed salary is riskier, so allow a smaller share
ANNUAL_RATE = 0.16           # assumed interest rate for the indicative loan amount
TENURE_MONTHS = 24


def _month(iso_date: str) -> str:
    return iso_date[:7]  # "2026-11-03" -> "2026-11"


def foir_for(income: float) -> float:
    return next(f for floor, f in FOIR_SLABS if income >= floor)


def loan_amount_for_emi(emi: float, annual_rate: float = ANNUAL_RATE, months: int = TENURE_MONTHS) -> float:
    """Principal that a given EMI can repay (standard reducing-balance EMI formula, inverted)."""
    if emi <= 0:
        return 0.0
    r = annual_rate / 12
    return emi * ((1 + r) ** months - 1) / (r * (1 + r) ** months)


def detect_recurring_emis(rows: list[dict]) -> list[dict]:
    """EMIs = EMI_LOAN debits to the same lender in 2+ different months with similar amounts (±10%)."""
    by_merchant: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        if r["category"] == "EMI_LOAN" and r["direction"] == "debit":
            by_merchant[r["merchant"]].append(r)
    emis = []
    for merchant, items in by_merchant.items():
        months = {_month(i["date"]) for i in items}
        amounts = [i["amount"] for i in items]
        typical = median(amounts)
        similar = all(abs(a - typical) <= 0.10 * typical for a in amounts)
        if len(months) >= 2 and similar:
            latest = max(items, key=lambda i: i["date"])
            emis.append({"lender": merchant, "monthly_emi": round(latest["amount"], 2),
                         "months_seen": len(months), "last_paid": latest["date"]})
    return sorted(emis, key=lambda e: -e["monthly_emi"])


def summarise(rows: list[dict]) -> dict:
    months = sorted({_month(r["date"]) for r in rows})
    monthly = {m: {"month": m, "income": 0.0, "spend": 0.0, "credits": 0.0, "debits": 0.0} for m in months}
    by_category: dict[str, float] = defaultdict(float)
    salary_by_month: dict[str, float] = defaultdict(float)
    income_by_month: dict[str, float] = defaultdict(float)
    bounces = 0

    for r in rows:
        m, amt, cat = _month(r["date"]), r["amount"], r["category"]
        if r["direction"] == "credit":
            monthly[m]["credits"] += amt
            if cat in INCOME_CATEGORIES:
                monthly[m]["income"] += amt
                income_by_month[m] += amt
            if cat == "SALARY":
                salary_by_month[m] += amt
        else:
            monthly[m]["debits"] += amt
            if cat not in NON_SPEND_CATEGORIES:
                monthly[m]["spend"] += amt
                by_category[cat] += amt
            if cat == "BOUNCE_PENALTY":
                bounces += 1

    # Income: median monthly salary if salary was seen in at least half the months, else median income.
    salaried = len(salary_by_month) >= max(1, len(months) // 2)
    source = salary_by_month if salaried else income_by_month
    monthly_income = median([source.get(m, 0.0) for m in months]) if months else 0.0

    emis = detect_recurring_emis(rows)
    existing_emi = sum(e["monthly_emi"] for e in emis)
    foir = foir_for(monthly_income) if salaried else min(foir_for(monthly_income), IRREGULAR_INCOME_FOIR_CAP)
    max_new_emi = max(0.0, monthly_income * foir - existing_emi)

    reasons = []
    if monthly_income < MIN_MONTHLY_INCOME:
        reasons.append(f"Monthly income below Rs {MIN_MONTHLY_INCOME:,}")
    if bounces:
        reasons.append(f"{bounces} EMI/cheque bounce(s) in the statement")
    if max_new_emi <= 0:
        reasons.append("Existing EMIs already use the full allowed share of income")
    if len(months) < 3:
        reasons.append("Less than 3 months of statement")

    for m in monthly.values():
        for k in ("income", "spend", "credits", "debits"):
            m[k] = round(m[k], 2)

    return {
        "period": {"from": rows[0]["date"], "to": rows[-1]["date"], "months": len(months)},
        "totals": {
            "credits": round(sum(r["amount"] for r in rows if r["direction"] == "credit"), 2),
            "debits": round(sum(r["amount"] for r in rows if r["direction"] == "debit"), 2),
            "transactions": len(rows),
        },
        "monthly": list(monthly.values()),
        "spend_by_category": dict(sorted(((k, round(v, 2)) for k, v in by_category.items()), key=lambda kv: -kv[1])),
        "eligibility": {
            "income_type": "salaried" if salaried else "irregular",
            "monthly_income": round(monthly_income, 2),
            "existing_emis": emis,
            "existing_emi_total": round(existing_emi, 2),
            "foir": foir,
            "current_foir": round(existing_emi / monthly_income, 3) if monthly_income else None,
            "max_new_emi": round(max_new_emi, 2),
            "indicative_loan_amount": round(loan_amount_for_emi(max_new_emi), -3),
            "assumptions": {"annual_rate": ANNUAL_RATE, "tenure_months": TENURE_MONTHS},
            "bounces": bounces,
            "eligible": not reasons,
            "reasons": reasons,
        },
    }
