from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..analysis import summarise
from ..categories import CATEGORIES
from ..config import settings
from ..db import get_db
from ..models import Analysis, User
from ..parsers import StatementParseError
from ..ratelimit import consume
from ..schemas import CategoryUpdate
from ..security import current_user
from ..service import analyse_file

router = APIRouter(prefix="/api/analyses", tags=["analyses"])


def _out(a: Analysis) -> dict:
    return {"id": a.id, "file_name": a.file_name, "bank": a.bank, "created_at": a.created_at.isoformat(), **a.result}


@router.post("", status_code=201)
async def create(file: UploadFile = File(...), user: User = Depends(current_user), db: Session = Depends(get_db)):
    content = await file.read(settings.max_upload_bytes + 1)
    if len(content) > settings.max_upload_bytes:
        raise HTTPException(status.HTTP_413_CONTENT_TOO_LARGE, "File too large (max 2 MB)")
    consume(db, user.id)  # rate limit before the expensive part
    try:
        result = analyse_file(content, file.filename or "statement.csv", db)
    except StatementParseError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(exc)) from None
    analysis = Analysis(user_id=user.id, file_name=(file.filename or "statement")[:255],
                        bank=result.pop("bank"), result=result)
    db.add(analysis)
    db.commit()
    return _out(analysis)


@router.get("")
def list_mine(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Analysis).where(Analysis.user_id == user.id).order_by(Analysis.created_at.desc()))
    return [{"id": a.id, "file_name": a.file_name, "bank": a.bank, "created_at": a.created_at.isoformat(),
             "months": a.result["summary"]["period"]["months"],
             "eligible": a.result["summary"]["eligibility"]["eligible"]} for a in rows]


def _get_owned(analysis_id: int, user: User, db: Session) -> Analysis:
    a = db.get(Analysis, analysis_id)
    if a is None or a.user_id != user.id:  # same 404 either way: don't reveal other users' ids
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Analysis not found")
    return a


@router.get("/{analysis_id}")
def get_one(analysis_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return _out(_get_owned(analysis_id, user, db))


@router.patch("/{analysis_id}/transactions/{index}")
def recategorise(analysis_id: int, index: int, body: CategoryUpdate,
                 user: User = Depends(current_user), db: Session = Depends(get_db)):
    """User fixes a wrong category (by default for all transactions from that merchant); summary is recomputed."""
    a = _get_owned(analysis_id, user, db)
    rows = [dict(r) for r in a.result["transactions"]]
    if not 0 <= index < len(rows):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Transaction not found")
    if CATEGORIES.get(body.category) not in (rows[index]["direction"], "any"):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, "Category not valid for this transaction")
    target = rows[index]
    for row in rows:
        same_merchant = row["merchant"] == target["merchant"] and row["direction"] == target["direction"]
        if row is target or (body.apply_to_merchant and same_merchant):
            row["category"], row["source"] = body.category, "user"
    a.result = {**a.result, "transactions": rows, "summary": summarise(rows)}  # new dict so SQLAlchemy saves it
    db.commit()
    return _out(a)


@router.delete("/{analysis_id}", status_code=204)
def delete(analysis_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.delete(_get_owned(analysis_id, user, db))
    db.commit()
