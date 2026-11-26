"""
Production AI Agent — Part 6 Final Project
"""
import json
import logging
import time
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.auth import verify_api_key
from app.config import settings
from app.cost_guard import check_budget, record_cost
from app.rate_limiter import check_rate_limit
from app.redis_client import redis_healthy
from utils.mock_llm import ask as llm_ask


class JsonFormatter(logging.Formatter):
    def format(self, record):
        log_obj = {
            "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(record.created)),
            "lvl": record.levelname,
            "msg": record.getMessage(),
            "logger": record.name,
        }
        if hasattr(record, "props") and isinstance(record.props, dict):
            log_obj.update(record.props)
        return json.dumps(log_obj, ensure_ascii=False)


handler = logging.StreamHandler()
handler.setFormatter(JsonFormatter())
root_logger = logging.getLogger()
root_logger.setLevel(logging.INFO)
root_logger.handlers = [handler]

logger = logging.getLogger("agent")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(
        "Agent starting up",
        extra={"props": {"event": "startup", "env": settings.environment, "port": settings.port}},
    )
    yield
    logger.info("Agent shutting down gracefully", extra={"props": {"event": "shutdown"}})


app = FastAPI(title="Production AI Agent", lifespan=lifespan)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    start_time = time.time()
    response: Response = await call_next(request)
    duration_ms = round((time.time() - start_time) * 1000, 2)
    logger.info(
        "HTTP request",
        extra={
            "props": {
                "event": "request",
                "path": request.url.path,
                "method": request.method,
                "status": response.status_code,
                "ms": duration_ms,
            }
        },
    )
    return response


class AskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    user_id: Optional[str] = None


@app.get("/health")
def health():
    """Liveness probe: Luôn trả 200 khi process đang chạy."""
    return {"status": "ok", "environment": settings.environment}


@app.get("/ready")
def ready():
    """Readiness probe: 200 khi Redis kết nối được, 503 khi Redis lỗi/mất kết nối."""
    if not redis_healthy():
        raise HTTPException(status_code=503, detail="Service not ready: Redis connection unavailable")
    return {"status": "ready", "redis": "connected"}


@app.post("/ask")
def ask(body: AskRequest, api_key: str = Depends(verify_api_key)):
    # 1. Rate limiting (429 nếu vượt)
    check_rate_limit(api_key)

    # 2. Cost guard trước khi gọi LLM (402 nếu hết budget)
    check_budget()

    # 3. Gọi LLM
    answer = llm_ask(body.question)

    # 4. Ghi nhận chi phí sau khi gọi
    in_tokens = max(1, len(body.question.split()) * 2)
    out_tokens = max(1, len(answer.split()) * 2)
    record_cost(in_tokens, out_tokens)

    return {"question": body.question, "answer": answer, "user_id": body.user_id}
