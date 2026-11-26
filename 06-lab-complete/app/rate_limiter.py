"""
Rate limiting (tiêu chí 7).
"""
import time
from fastapi import HTTPException
from app.config import settings
from app.redis_client import get_redis_client


def check_rate_limit(key: str) -> None:
    client = get_redis_client()
    if client is None:
        return

    now = time.time()
    window_start = now - 60.0
    redis_key = f"rate_limit:{key}"

    try:
        pipe = client.pipeline()
        pipe.zremrangebyscore(redis_key, 0, window_start)
        pipe.zcard(redis_key)
        pipe.zadd(redis_key, {str(now): now})
        pipe.expire(redis_key, 60)
        results = pipe.execute()

        request_count = results[1]
        limit = settings.rate_limit_per_minute

        if request_count >= limit:
            raise HTTPException(
                status_code=429,
                detail=f"Rate limit exceeded: max {limit} requests per minute",
                headers={"Retry-After": "60"},
            )
    except HTTPException:
        raise
    except Exception:
        # Nếu Redis lỗi tạm thời, không chặn request
        pass
