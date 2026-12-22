"""Categorise every transaction: rules first, then cache, then the LLM, then a safe fallback."""
from sqlalchemy import select
from sqlalchemy.orm import Session

from .categories import CATEGORIES
from .llm import LLMError, classify_batch
from .masking import mask, merchant_key
from .models import CategoryCache
from .parsers import Txn
from .rules import categorise_by_rules

BATCH_SIZE = 40


def _valid(category: str, direction: str) -> bool:
    return CATEGORIES.get(category) in (direction, "any")


def categorise(txns: list[Txn], db: Session, *, classifier=None) -> tuple[list[dict], dict]:
    """Returns (rows, stats). `classifier` is injectable so tests don't call the real LLM."""
    classifier = classifier or classify_batch
    rows = [{"date": t.date.isoformat(), "description": t.description, "amount": t.amount,
             "direction": t.direction, "balance": t.balance, "merchant": merchant_key(t.description),
             "category": None, "source": None} for t in txns]
    stats = {"rules": 0, "cache": 0, "llm": 0, "fallback": 0}

    # 1) rules
    for r in rows:
        cat = categorise_by_rules(r["description"], r["direction"])
        if cat:
            r["category"], r["source"] = cat, "rules"
            stats["rules"] += 1

    # 2) cache, keyed by (merchant, direction)
    pending = {(r["merchant"], r["direction"]) for r in rows if r["category"] is None}
    known: dict[tuple[str, str], str] = {}
    if pending:
        merchants = {m for m, _ in pending}
        for c in db.scalars(select(CategoryCache).where(CategoryCache.merchant_key.in_(merchants))):
            if (c.merchant_key, c.direction) in pending:
                known[(c.merchant_key, c.direction)] = c.category

    # 3) LLM for unique unknown merchants only, in batches; one masked sample description each
    unknown = sorted(pending - known.keys())
    sample_text = {}
    for r in rows:
        key = (r["merchant"], r["direction"])
        if key in pending and key not in sample_text:
            sample_text[key] = mask(r["description"])
    llm_results: dict[tuple[str, str], tuple[str, str]] = {}
    for start in range(0, len(unknown), BATCH_SIZE):
        batch = unknown[start:start + BATCH_SIZE]
        items = [{"id": i, "text": sample_text[k], "direction": k[1]} for i, k in enumerate(batch)]
        try:
            answer = classifier(items)
        except LLMError:
            answer = {}
        for i, key in enumerate(batch):
            cat = answer.get(i)
            if cat and _valid(cat, key[1]):
                llm_results[key] = (cat, "llm")
            else:
                llm_results[key] = ("OTHER", "fallback")

    # save new LLM answers to the cache (fallbacks are not cached, so they get retried later)
    for (merchant, direction), (cat, source) in llm_results.items():
        if source == "llm":
            db.add(CategoryCache(merchant_key=merchant[:255], direction=direction, category=cat, source=source))
    if llm_results:
        try:
            db.commit()
        except Exception:  # another request cached the same merchant at the same time; that's fine
            db.rollback()

    for r in rows:
        if r["category"] is not None:
            continue
        key = (r["merchant"], r["direction"])
        if key in known:
            r["category"], r["source"] = known[key], "cache"
        else:
            r["category"], r["source"] = llm_results[key]
        stats[r["source"]] += 1
    return rows, stats
