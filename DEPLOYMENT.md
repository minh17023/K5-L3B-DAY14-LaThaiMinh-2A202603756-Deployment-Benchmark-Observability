# Deployment Information

## Public URL
https://agent-part6.onrender.com

## Platform
Render (Free Tier)

## Test Commands

### 1. Health Check (Liveness Probe)
```bash
curl -sS -o /dev/null -w '%{http_code}\n' https://agent-part6.onrender.com/health
# Expected: 200
```

### 2. Readiness Check (Readiness Probe with Redis)
```bash
curl -sS -o /dev/null -w '%{http_code}\n' https://agent-part6.onrender.com/ready
# Expected: 200
```

### 3. API Test without Key (Authentication Required)
```bash
curl -sS -o /dev/null -w '%{http_code}\n' -X POST https://agent-part6.onrender.com/ask \
  -H "Content-Type: application/json" \
  -d '{"question":"Hello"}'
# Expected: 401
```

### 4. API Test with Valid Key
```bash
curl -sS -o /dev/null -w '%{http_code}\n' -X POST https://agent-part6.onrender.com/ask \
  -H "X-API-Key: $AGENT_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"question":"Hello"}'
# Expected: 200
```

## Environment Variables Set
- `PORT`: `8000`
- `ENVIRONMENT`: `production`
- `AGENT_API_KEY`: `[Key bí mật thiết lập trên Render Dashboard]`
- `REDIS_URL`: `[Upstash Redis Connection String]`
- `RATE_LIMIT_PER_MINUTE`: `10`
- `DAILY_BUDGET_USD`: `10.0`

## Screenshots
- [Deployment dashboard](screenshots/dashboard.png)
- [Service running](screenshots/running.png)
- [Test results](screenshots/test.png)
