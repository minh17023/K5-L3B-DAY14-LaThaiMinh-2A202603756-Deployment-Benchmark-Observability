"""
Cost guard (tiêu chí 8).
"""
import datetime
from fastapi import HTTPException
from app.config import settings
from app.redis_client import get_redis_client

# Giá USD / 1K tokens
PRICE_INPUT_PER_1K = 0.00015
PRICE_OUTPUT_PER_1K = 0.0006


def _cost_key() -> str:
    today = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    return f"cost_guard:budget:{today}"


def check_budget() -> None:
    """Gọi TRƯỚC khi gọi LLM. Hết budget → raise HTTPException(status_code=402)."""
    client = get_redis_client()
    if client is None:
        return

    try:
        val = client.get(_cost_key())
        current_spent = float(val) if val else 0.0
        if current_spent >= settings.daily_budget_usd:
            raise HTTPException(
                status_code=402,
                detail=f"Daily budget exceeded: spent ${current_spent:.6f} / limit ${settings.daily_budget_usd:.6f}",
            )
    except HTTPException:
        raise
    except Exception:
        pass


def record_cost(input_tokens: int, output_tokens: int) -> float:
    """Gọi SAU khi gọi LLM. Cộng chi phí của request vào tổng, trả về chi phí request."""
    cost = (input_tokens / 1000.0 * PRICE_INPUT_PER_1K) + (output_tokens / 1000.0 * PRICE_OUTPUT_PER_1K)
    client = get_redis_client()
    if client is not None:
        try:
            client.incrbyfloat(_cost_key(), cost)
            client.expire(_cost_key(), 86400 * 2)
        except Exception:
            pass
    return cost
