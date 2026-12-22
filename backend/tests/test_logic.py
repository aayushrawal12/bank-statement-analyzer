from app.analysis import foir_for, loan_amount_for_emi, summarise
from app.masking import mask, merchant_key
from app.rules import categorise_by_rules


def test_masking_removes_ids():
    text = "UPI/DR/412345678901/RAHUL/HDFC/rahul.k@okhdfcbank/9876543210 a@b.com"
    masked = mask(text)
    assert "412345678901" not in masked and "9876543210" not in masked
    assert "rahul.k@okhdfcbank" not in masked and "a@b.com" not in masked
    assert "XXXX8901" in masked


def test_merchant_key_is_stable_across_refs():
    a = merchant_key("UPI/DR/111111111111/SWIGGY/YESB/swiggy@ybl/Payment")
    b = merchant_key("UPI/DR/222222222222/SWIGGY/YESB/swiggy@ybl/Payment")
    assert a == b and "SWIGGY" in a


def test_rules_respect_direction():
    assert categorise_by_rules("NEFT CR-ACME-SALARY NOV", "credit") == "SALARY"
    assert categorise_by_rules("ACH D- ZERODHA BROKING SIP", "debit") == "INVESTMENTS"
    assert categorise_by_rules("ACH D- BAJAJ FINANCE LTD", "debit") == "EMI_LOAN"
    assert categorise_by_rules("SWIGGY REFUND", "credit") == "REFUND"


def test_foir_and_loan_amount():
    assert foir_for(120000) == 0.60 and foir_for(30000) == 0.50 and foir_for(10000) == 0.40
    assert round(loan_amount_for_emi(10000, 0.12, 12)) == 112551  # standard EMI table value


def _row(d, amount, direction, category, merchant="X"):
    return {"date": d, "amount": amount, "direction": direction, "category": category, "merchant": merchant}


def test_eligibility_with_recurring_emi():
    rows = []
    for m in ("2026-08", "2026-09", "2026-10"):
        rows += [_row(f"{m}-01", 60000, "credit", "SALARY"),
                 _row(f"{m}-05", 8000, "debit", "EMI_LOAN", "BAJAJ FINANCE"),
                 _row(f"{m}-09", 2000, "debit", "FOOD_DINING")]
    rows.append(_row("2026-10-20", 15000, "debit", "EMI_LOAN", "ONE OFF LOAN"))  # seen once: not an EMI
    e = summarise(rows)["eligibility"]
    assert e["monthly_income"] == 60000
    assert e["existing_emi_total"] == 8000
    assert e["max_new_emi"] == 60000 * 0.55 - 8000
    assert e["eligible"] is True


def test_not_eligible_with_bounce_and_low_income():
    rows = [_row(f"2026-0{m}-01", 12000, "credit", "SALARY") for m in (7, 8, 9)]
    rows.append(_row("2026-09-06", 590, "debit", "BOUNCE_PENALTY"))
    e = summarise(rows)["eligibility"]
    assert e["eligible"] is False and len(e["reasons"]) == 2
