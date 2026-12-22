"""Per-user token bucket stored in Postgres.

Each user has a bucket of `capacity` tokens that refills continuously over `refill_seconds`.
An analysis costs 1 token. The row is locked with SELECT ... FOR UPDATE so two requests
from the same user at the same moment can't both spend the last token.
"""
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from .config import settings
from .models import RateBucket


def consume(db: Session, user_id: int, cost: float = 1.0, now: datetime | None = None) -> float:
    now = now or datetime.now(timezone.utc)
    capacity = float(settings.rate_capacity)
    rate = capacity / settings.rate_refill_seconds  # tokens per second

    bucket = db.scalars(select(RateBucket).where(RateBucket.user_id == user_id).with_for_update()).first()
    if bucket is None:
        bucket = RateBucket(user_id=user_id, tokens=capacity, updated_at=now, requests=0)
        db.add(bucket)
        db.flush()

    last = bucket.updated_at if bucket.updated_at.tzinfo else bucket.updated_at.replace(tzinfo=timezone.utc)
    tokens = min(capacity, bucket.tokens + (now - last).total_seconds() * rate)
    if tokens < cost:
        db.rollback()
        retry_after = int((cost - tokens) / rate) + 1
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS,
                            f"Limit reached. Try again in {retry_after // 60 + 1} min.",
                            headers={"Retry-After": str(retry_after)})
    bucket.tokens, bucket.updated_at, bucket.requests = tokens - cost, now, bucket.requests + 1
    db.commit()
    return bucket.tokens
