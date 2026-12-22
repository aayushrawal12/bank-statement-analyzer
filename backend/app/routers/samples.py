"""Built-in synthetic statements so anyone can try the app without logging in."""
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..db import get_db
from ..service import analyse_file

router = APIRouter(prefix="/api/samples", tags=["samples"])

SAMPLES_DIR = Path(__file__).resolve().parents[2] / "samples"
SAMPLES = {
    "salaried-no-loans": ("Salaried, no loans", "hdfc_salaried_no_loans.csv"),
    "salaried-two-emis": ("Salaried, two running EMIs", "icici_salaried_two_emis.csv"),
    "irregular-income": ("Freelancer, irregular income", "sbi_irregular_income.csv"),
}
_cache: dict[str, dict] = {}  # results never change, so compute once per server process


@router.get("")
def list_samples():
    return [{"id": k, "title": title, "file_name": f} for k, (title, f) in SAMPLES.items()]


@router.get("/{sample_id}")
def analyse_sample(sample_id: str, db: Session = Depends(get_db)):
    if sample_id not in SAMPLES:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Unknown sample")
    if sample_id not in _cache:
        title, file_name = SAMPLES[sample_id]
        result = analyse_file((SAMPLES_DIR / file_name).read_bytes(), file_name, db)
        _cache[sample_id] = {"id": sample_id, "file_name": file_name, "title": title, **result}
    return _cache[sample_id]
