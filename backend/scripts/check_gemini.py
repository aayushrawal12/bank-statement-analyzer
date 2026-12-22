"""Quick check that GEMINI_API_KEY works and the configured model answers.

Run from backend/:  python scripts/check_gemini.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import httpx  # noqa: E402

from app.config import settings  # noqa: E402
from app.llm import classify_batch  # noqa: E402

if not settings.gemini_api_key:
    sys.exit("GEMINI_API_KEY is empty")

r = httpx.get("https://generativelanguage.googleapis.com/v1beta/models",
              headers={"x-goog-api-key": settings.gemini_api_key}, timeout=20)
r.raise_for_status()
names = [m["name"].removeprefix("models/") for m in r.json().get("models", [])
         if "generateContent" in m.get("supportedGenerationMethods", [])]
print("Configured model:", settings.gemini_model, "| available:", settings.gemini_model in names)
print("Flash models you can use:", [n for n in names if "flash" in n][:8])

print(classify_batch([
    {"id": 0, "text": "UPI/DR/XXXX1234/CHAAYOS/YESB/[UPI_ID]/Order", "direction": "debit"},
    {"id": 1, "text": "IMPS/P2A/XXXX5678/NORTHWIND LABS/INVOICE", "direction": "credit"},
    {"id": 2, "text": "UPI/CR/XXXX9012/AMIT VERMA/SBIN/[UPI_ID]/Split", "direction": "credit"},
]))
