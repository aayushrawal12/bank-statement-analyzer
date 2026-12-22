"""Generate 3 synthetic (fake) bank statements in HDFC, ICICI and SBI export formats.

All names, numbers and merchants are made up. Run: python scripts/make_samples.py
"""
import csv
import random
from datetime import date, timedelta
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / "samples"
START, MONTHS = date(2026, 6, 1), 6
rng = random.Random(42)


def ref(n=12):
    return "".join(rng.choice("0123456789") for _ in range(n))


def month_days(i):
    first = date(START.year + (START.month - 1 + i) // 12, (START.month - 1 + i) % 12 + 1, 1)
    nxt = date(first.year + first.month // 12, first.month % 12 + 1, 1)
    return first, (nxt - first).days


SPEND = [  # (narration template, min, max, times per month)
    ("UPI/DR/{r}/SWIGGY/YESB/swiggy.order@ybl/Payment", 180, 650, 6),
    ("UPI/DR/{r}/ZOMATO LTD/HDFC/zomato@hdfcbank/Order", 220, 800, 4),
    ("UPI/DR/{r}/BLINKIT/ICIC/blinkit.pay@icici/Groceries", 300, 1400, 5),
    ("POS {r4} AMAZON PAY INDIA PVT", 400, 3500, 2),
    ("UPI/DR/{r}/UBER INDIA/AXIS/uber@axisbank/Ride", 150, 480, 6),
    ("UPI/DR/{r}/DMRC METRO RECHARGE/SBIN/dmrc@sbi/Card", 200, 500, 2),
    ("BILLPAY/{r}/AIRTEL POSTPAID", 599, 599, 1),
    ("BILLPAY/{r}/BSES RAJDHANI ELECTRICITY", 900, 2600, 1),
    ("UPI/DR/{r}/NETFLIX COM/HDFC/netflix@hdfcbank/Subscription", 199, 199, 1),
    ("UPI/DR/{r}/KAFFEINE CAFE HAUZ KHAS/PAYTM/kaffeine@paytm/Food", 250, 700, 2),
    ("UPI/DR/{r}/SHARMA GENERAL STORE/PAYTM/q{r4}@paytm/Shop", 120, 900, 3),
    ("UPI/DR/{r}/APOLLO PHARMACY/ICIC/apollo@icici/Medicine", 150, 1200, 1),
    ("ATW-{r4}-NOIDA SEC 18 ATM", 2000, 5000, 1),
    ("UPI/DR/{r}/CHAAYOS/YESB/chaayos@ybl/Order", 160, 420, 2),
    ("UPI/DR/{r}/HALDIRAM SNACKS/HDFC/haldiram@hdfcbank/Food", 200, 650, 1),
    ("UPI/DR/{r}/URBAN COMPANY/ICIC/urbanclap@icici/Service", 450, 1500, 1),
    ("UPI/DR/{r}/CULTFIT/AXIS/curefit@axisbank/Membership", 1499, 1499, 1),
    ("POS {r4} LENSKART SOLUTIONS", 900, 2500, 0),
    ("UPI/DR/{r}/GUPTA DAIRY/PAYTM/q{r4}@paytm/Milk", 600, 900, 1),
]


def build(profile):
    txns = []
    for i in range(MONTHS):
        first, days = month_days(i)
        d = lambda day: first + timedelta(days=min(day, days) - 1)
        if profile["salary"]:
            txns.append((d(1), f"NEFT CR-{ref(4)}{ref(6)}-{profile['employer']}-SALARY {first:%b %Y}".upper(), 0, profile["salary"]))
        else:  # freelancer: 1-3 client payments of varying size
            for _ in range(rng.randint(1, 3)):
                txns.append((d(rng.randint(2, 26)), f"IMPS/P2A/{ref()}/{rng.choice(['PIXELCRAFT STUDIO', 'BLUEORBIT MEDIA', 'NORTHWIND LABS'])}/INVOICE",
                             0, rng.choice([18000, 25000, 32000, 41000, 12500])))
        txns.append((d(3), f"UPI/DR/{ref()}/RAJESH KUMAR/HDFC/rajesh.k{ref(2)}@okhdfcbank/RENT {first:%b}", profile["rent"], 0))
        for emi in profile["emis"]:
            txns.append((d(emi["day"]), emi["text"].format(r=ref(10)), emi["amount"], 0))
        txns.append((d(5), f"ACH D- ZERODHA BROKING SIP-{ref(8)}", profile["sip"], 0)) if profile["sip"] else None
        for text, lo, hi, times in SPEND:
            for _ in range(times):
                amt = lo if lo == hi else round(rng.uniform(lo, hi), 0)
                txns.append((d(rng.randint(1, 28)), text.format(r=ref(), r4=ref(4)), amt * profile["spend_factor"], 0))
        if rng.random() < 0.5:
            txns.append((d(rng.randint(5, 25)), f"UPI/CR/{ref()}/AMIT VERMA/SBIN/amitv{ref(2)}@oksbi/Split", 0, rng.choice([450, 800, 1200])))
        if profile.get("bounce_month") == i:
            txns.append((d(6), f"ACH RTN CHGS-INSUFFICIENT BAL-{ref(6)}", 590, 0))
        txns.append((d(28), f"UPI/DR/{ref()}/SELF TRANSFER/KKBK/self@kotak/Savings", profile["savings"], 0)) if profile["savings"] else None
    txns.append((month_days(MONTHS - 1)[0] + timedelta(days=27), "CREDIT INTEREST INT.PD", 0, 142.0))
    txns.sort(key=lambda t: t[0])
    bal, out = profile["opening"], []
    for dt, text, dr, cr in txns:
        dr, cr = round(dr, 2), round(cr, 2)
        bal = round(bal - dr + cr, 2)
        out.append((dt, text, dr, cr, bal))
    return out


def fmt(x):
    return f"{x:,.2f}" if x else ""


def write_hdfc(rows, path):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["HDFC BANK Ltd.  Statement of account"])
        w.writerow(["Account No :", "XXXXXXXX4821", "Customer Name :", "DEMO USER A"])
        w.writerow([f"Statement From : {START:%d/%m/%Y}  To : 30/11/2026"])
        w.writerow([])
        w.writerow(["Date", "Narration", "Chq./Ref.No.", "Value Dt", "Withdrawal Amt.", "Deposit Amt.", "Closing Balance"])
        for dt, text, dr, cr, bal in rows:
            w.writerow([f"{dt:%d/%m/%y}", text, ref(16), f"{dt:%d/%m/%y}", fmt(dr), fmt(cr), fmt(bal)])
        w.writerow([])
        w.writerow(["**This is a computer generated statement**"])


def write_icici(rows, path):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["DETAILED STATEMENT"])
        w.writerow(["Account Number", "XXXXXXXX7730 ( INR ) - DEMO USER B"])
        w.writerow([])
        w.writerow(["S No.", "Value Date", "Transaction Date", "Cheque Number", "Transaction Remarks",
                    "Withdrawal Amount (INR )", "Deposit Amount (INR )", "Balance (INR )"])
        for i, (dt, text, dr, cr, bal) in enumerate(rows, 1):
            w.writerow([i, f"{dt:%d/%m/%Y}", f"{dt:%d/%m/%Y}", "-", text, fmt(dr) or "0.00", fmt(cr) or "0.00", fmt(bal)])


def write_sbi(rows, path):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Account Name", ":", "DEMO USER C"])
        w.writerow(["Account Number", ":", "XXXXXXX0912"])
        w.writerow(["Branch", ":", "DEMO BRANCH"])
        w.writerow([])
        w.writerow(["Txn Date", "Value Date", "Description", "Ref No./Cheque No.", "Debit", "Credit", "Balance"])
        for dt, text, dr, cr, bal in rows:
            w.writerow([f"{dt:%d %b %Y}", f"{dt:%d %b %Y}", text, ref(10), fmt(dr), fmt(cr), fmt(bal)])


PROFILES = {
    "hdfc_salaried_no_loans.csv": (write_hdfc, dict(salary=78500, employer="ACME TECH PVT LTD", rent=18000, emis=[],
                                                    sip=5000, spend_factor=1.0, savings=15000, opening=42000)),
    "icici_salaried_two_emis.csv": (write_icici, dict(salary=62000, employer="BRIGHTPATH SOLUTIONS", rent=14000, sip=0,
                                                      emis=[dict(day=5, amount=8450, text="ACH D- BAJAJ FINANCE LTD-{r}"),
                                                            dict(day=10, amount=6200, text="NACH DR HDFC BANK PERSONAL LOAN {r}")],
                                                      spend_factor=0.9, savings=0, opening=18500, bounce_month=3)),
    "sbi_irregular_income.csv": (write_sbi, dict(salary=0, employer="", rent=11000, emis=[dict(day=7, amount=3100, text="NACH DR TVS CREDIT EMI {r}")],
                                                 sip=0, spend_factor=0.7, savings=0, opening=65000)),
}

if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    for name, (writer, profile) in PROFILES.items():
        rows = build(profile)
        writer(rows, OUT / name)
        print(f"{name}: {len(rows)} transactions, closing balance {rows[-1][4]:,.2f}")
