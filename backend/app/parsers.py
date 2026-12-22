"""Read bank statement exports (CSV / Excel) into one common format.

Real exports have a few lines of account info before the table, and every bank names
its columns differently. So we (1) find the header row, (2) map column names to our
fields, (3) clean dates and amounts.
"""
import csv
import io
import re
from dataclasses import dataclass
from datetime import date

import pandas as pd


class StatementParseError(ValueError):
    pass


@dataclass
class Txn:
    date: date
    description: str
    amount: float          # always positive
    direction: str         # "debit" or "credit"
    balance: float | None


# column-name keywords for each field (lower-case, matched with "contains")
DATE_KEYS = ["txn date", "transaction date", "date", "value dt", "value date"]
DESC_KEYS = ["narration", "description", "transaction remarks", "remarks", "particulars", "details"]
DEBIT_KEYS = ["withdrawal", "debit", "dr amount", "withdrawl"]
CREDIT_KEYS = ["deposit", "credit", "cr amount"]
BALANCE_KEYS = ["closing balance", "balance"]

BANK_SIGNATURES = {
    "HDFC": ["narration", "withdrawal amt", "deposit amt"],
    "ICICI": ["transaction remarks", "withdrawal amount", "deposit amount"],
    "SBI": ["txn date", "description", "debit", "credit"],
}


def _read_raw(content: bytes, filename: str) -> pd.DataFrame:
    name = filename.lower()
    try:
        if name.endswith((".xlsx", ".xls")):
            return pd.read_excel(io.BytesIO(content), header=None, dtype=str)
        if name.endswith(".csv"):
            # csv module, not pandas: rows before the table have fewer columns than the table
            text = content.decode("utf-8-sig", errors="replace")
            rows = list(csv.reader(io.StringIO(text)))
            width = max((len(r) for r in rows), default=0)
            return pd.DataFrame([r + [None] * (width - len(r)) for r in rows])
    except Exception as exc:  # corrupt / unreadable file
        raise StatementParseError(f"Could not read the file: {exc}") from exc
    raise StatementParseError("Only .csv, .xls and .xlsx statements are supported.")


def _find_header_row(raw: pd.DataFrame) -> int:
    for i in range(min(len(raw), 40)):
        cells = [str(c).strip().lower() for c in raw.iloc[i].tolist() if pd.notna(c)]
        joined = " | ".join(cells)
        has_date = any(k in joined for k in ("date", "dt"))
        has_desc = any(k in joined for k in DESC_KEYS)
        has_amount = any(k in joined for k in DEBIT_KEYS + CREDIT_KEYS)
        if has_date and has_desc and has_amount:
            return i
    raise StatementParseError("Could not find the transactions table (date / description / amount columns).")


def _pick(columns: list[str], keys: list[str], exclude: set[str] = frozenset()) -> str | None:
    for key in keys:                       # keys are in priority order
        for col in columns:
            if col not in exclude and key in col:
                return col
    return None


def detect_bank(columns: list[str]) -> str:
    joined = " | ".join(columns)
    for bank, sig in BANK_SIGNATURES.items():
        if all(s in joined for s in sig):
            return bank
    return "OTHER"


def _to_amount(value) -> float:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return 0.0
    text = re.sub(r"[^\d.\-]", "", str(value))  # drop commas, currency, spaces
    if text in ("", "-", ".", "-."):
        return 0.0
    try:
        return abs(float(text))
    except ValueError:
        return 0.0


def _to_date(value) -> date | None:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    text = str(value).strip()
    if not text or not re.search(r"\d", text):
        return None
    try:
        parsed = pd.to_datetime(text, dayfirst=True, errors="coerce")  # Indian banks: DD/MM/YY
    except (ValueError, TypeError):
        return None
    return None if pd.isna(parsed) else parsed.date()


def parse_statement(content: bytes, filename: str) -> tuple[str, list[Txn]]:
    raw = _read_raw(content, filename)
    header_idx = _find_header_row(raw)
    header = [str(c).strip().lower() if pd.notna(c) else f"col{j}" for j, c in enumerate(raw.iloc[header_idx])]
    body = raw.iloc[header_idx + 1:].reset_index(drop=True)
    body.columns = header

    date_col = _pick(header, DATE_KEYS)
    desc_col = _pick(header, DESC_KEYS)
    debit_col = _pick(header, DEBIT_KEYS)
    credit_col = _pick(header, CREDIT_KEYS, exclude={debit_col})
    balance_col = _pick(header, BALANCE_KEYS, exclude={debit_col, credit_col})
    if not (date_col and desc_col and debit_col and credit_col):
        raise StatementParseError("Statement needs date, description, debit and credit columns.")

    txns: list[Txn] = []
    for _, row in body.iterrows():
        d = _to_date(row[date_col])
        desc = str(row[desc_col]).strip() if pd.notna(row[desc_col]) else ""
        if d is None or not desc or desc.lower() == "nan":
            continue  # footer lines, totals, blank rows
        debit, credit = _to_amount(row[debit_col]), _to_amount(row[credit_col])
        if debit == 0 and credit == 0:
            continue
        txns.append(Txn(
            date=d,
            description=re.sub(r"\s+", " ", desc),
            amount=round(debit or credit, 2),
            direction="debit" if debit else "credit",
            balance=_to_amount(row[balance_col]) if balance_col else None,
        ))

    if not txns:
        raise StatementParseError("No transactions found in the file.")
    if len(txns) > 5000:
        raise StatementParseError("Statement too large (max 5000 transactions).")
    txns.sort(key=lambda t: t.date)
    return detect_bank(header), txns
