"""One place that runs the full pipeline: parse -> categorise -> summarise."""
from sqlalchemy.orm import Session

from .analysis import summarise
from .categorise import categorise
from .parsers import parse_statement


def analyse_file(content: bytes, filename: str, db: Session) -> dict:
    bank, txns = parse_statement(content, filename)
    rows, stats = categorise(txns, db)
    return {"bank": bank, "categorised_by": stats, "summary": summarise(rows), "transactions": rows}
