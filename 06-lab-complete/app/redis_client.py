"""
Kết nối Redis dùng chung cho rate limiter và cost guard.
"""
from typing import Optional
import redis
from app.config import settings

_redis_client: Optional[redis.Redis] = None


def get_redis_client() -> Optional[redis.Redis]:
    global _redis_client
    if _redis_client is None and settings.redis_url:
        try:
            _redis_client = redis.from_url(
                settings.redis_url,
                decode_responses=True,
                socket_timeout=1.5,
                socket_connect_timeout=1.5,
            )
        except Exception:
            _redis_client = None
    return _redis_client


r = get_redis_client()


def redis_healthy() -> bool:
    """Kiểm tra Redis sẵn sàng hay không. Nếu lỗi hoặc rỗng -> False."""
    client = get_redis_client()
    if client is None:
        return False
    try:
        return bool(client.ping())
    except Exception:
        return False
