"""Gemini call that classifies merchants into our fixed categories, returning strict JSON."""
import json
import logging
import time

import httpx

from .categories import CATEGORIES
from .config import settings

log = logging.getLogger(__name__)

API = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

PROMPT = """You categorise Indian bank-statement transactions.
For each item, pick exactly one category from this list: {categories}.
Rules:
- "direction" says if money went out (debit) or came in (credit). Never give a debit an income category.
- UPI/IMPS/NEFT payments to a person's name (not a business) are TRANSFER.
- If you are not reasonably sure, use OTHER.
Return a JSON array of objects: {{"id": <same id>, "category": <category>}}, one per item, nothing else.

Items:
{items}"""

RESPONSE_SCHEMA = {
    "type": "ARRAY",
    "items": {
        "type": "OBJECT",
        "properties": {"id": {"type": "INTEGER"}, "category": {"type": "STRING", "enum": list(CATEGORIES)}},
        "required": ["id", "category"],
    },
}


class LLMError(RuntimeError):
    pass


def classify_batch(items: list[dict], *, retries: int = 2, timeout: float = 60.0) -> dict[int, str]:
    """items: [{"id": 0, "text": "SWIGGY", "direction": "debit"}] -> {0: "FOOD_DINING"}.

    Retries on rate limits / server errors with exponential backoff.
    Raises LLMError if the model is unavailable, so the caller can fall back.
    """
    if not settings.gemini_api_key:
        raise LLMError("GEMINI_API_KEY not configured")

    body = {
        "contents": [{"parts": [{"text": PROMPT.format(categories=", ".join(CATEGORIES),
                                                        items=json.dumps(items, ensure_ascii=False))}]}],
        "generationConfig": {
            "temperature": 0,
            "responseMimeType": "application/json",
            "responseSchema": RESPONSE_SCHEMA,
        },
    }
    if settings.gemini_thinking_level:
        # simple classification needs little "thinking"; less thinking = faster answers
        body["generationConfig"]["thinkingConfig"] = {"thinkingLevel": settings.gemini_thinking_level}
    url = API.format(model=settings.gemini_model)
    headers = {"x-goog-api-key": settings.gemini_api_key}  # key in a header, never in the URL/logs

    for attempt in range(retries + 1):
        try:
            resp = httpx.post(url, json=body, headers=headers, timeout=timeout)
            if resp.status_code in (429, 500, 502, 503, 504) and attempt < retries:
                time.sleep(2 ** attempt)  # 1s, 2s
                continue
            if resp.status_code >= 400:
                # log Google's error message (never the key) so failures are easy to debug
                detail = resp.json().get("error", {}).get("message", "") if resp.headers.get("content-type", "").startswith("application/json") else ""
                log.warning("Gemini %s: %s", resp.status_code, detail[:300])
            resp.raise_for_status()
            text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
            parsed = json.loads(text)
            return {int(x["id"]): x["category"] for x in parsed if x.get("category") in CATEGORIES}
        except (httpx.HTTPError, KeyError, IndexError, ValueError, TypeError) as exc:
            if attempt >= retries:
                log.warning("LLM classification failed: %s", type(exc).__name__)
                raise LLMError(str(type(exc).__name__)) from exc
            time.sleep(2 ** attempt)
    raise LLMError("unreachable")
