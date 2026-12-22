"""Check that GEMINI_API_KEY works, and time each candidate model on a tiny classification.

Run from backend/:  python scripts/check_gemini.py
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.config import settings  # noqa: E402
from app.llm import LLMError, classify_batch  # noqa: E402

if not settings.gemini_api_key:
    sys.exit("GEMINI_API_KEY is empty")

ITEMS = [
    {"id": 0, "text": "UPI/DR/XXXX1234/CHAAYOS/YESB/[UPI_ID]/Order", "direction": "debit"},
    {"id": 1, "text": "IMPS/P2A/XXXX5678/NORTHWIND LABS/INVOICE", "direction": "credit"},
    {"id": 2, "text": "UPI/CR/XXXX9012/AMIT VERMA/SBIN/[UPI_ID]/Split", "direction": "credit"},
]

start = time.time()
try:
    result = classify_batch(ITEMS, retries=0, timeout=60)
    print(f"OK    {settings.gemini_model}  {time.time() - start:.1f}s  {result}")
except LLMError as exc:
    sys.exit(f"FAIL  {settings.gemini_model}  {exc}")
