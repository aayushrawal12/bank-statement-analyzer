from pathlib import Path

import pytest

from app.parsers import StatementParseError, parse_statement

SAMPLES = Path(__file__).resolve().parents[1] / "samples"


@pytest.mark.parametrize("file_name,bank", [
    ("hdfc_salaried_no_loans.csv", "HDFC"),
    ("icici_salaried_two_emis.csv", "ICICI"),
    ("sbi_irregular_income.csv", "SBI"),
])
def test_parses_each_bank_format(file_name, bank):
    detected, txns = parse_statement((SAMPLES / file_name).read_bytes(), file_name)
    assert detected == bank
    assert len(txns) > 200
    assert all(t.amount > 0 and t.direction in ("debit", "credit") for t in txns)
    assert txns == sorted(txns, key=lambda t: t.date)


def test_generic_columns_and_amount_cleanup():
    csv = ("Some bank\n\nDate,Particulars,Dr Amount,Cr Amount,Balance\n"
           "05-11-2026,ZOMATO ORDER,\"1,250.50\",,10000\n"
           "06-11-2026,SALARY NOV,,\"50,000.00\",60000\n"
           "Total,,1250.5,50000,\n").encode()
    bank, txns = parse_statement(csv, "x.csv")
    assert bank == "OTHER"
    assert [(t.amount, t.direction) for t in txns] == [(1250.5, "debit"), (50000.0, "credit")]
    assert txns[0].date.isoformat() == "2026-11-05"  # day first, Indian format


def test_excel_upload(tmp_path):
    import pandas as pd
    path = tmp_path / "s.xlsx"
    pd.DataFrame({"Txn Date": ["01/10/2026"], "Description": ["UBER RIDE"], "Debit": ["300"], "Credit": [""]}).to_excel(path, index=False)
    _, txns = parse_statement(path.read_bytes(), "s.xlsx")
    assert txns[0].amount == 300


@pytest.mark.parametrize("content,name", [(b"hello", "a.pdf"), (b"a,b\n1,2\n", "a.csv")])
def test_rejects_bad_files(content, name):
    with pytest.raises(StatementParseError):
        parse_statement(content, name)
