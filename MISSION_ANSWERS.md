# Day 14 Lab - Mission Answers

## Part 1: Localhost vs Production

### Exercise 1.1: Anti-patterns found (`01-localhost-vs-production/develop/app.py`)

1. **Hardcode secrets (API key & DB password) trong source code**
   - **`develop/app.py` (dòng 17–18):**
     `OPENAI_API_KEY = "sk-hardcoded-fake-key-never-do-this"` và `DATABASE_URL = "postgresql://admin:password123@localhost:5432/mydb"`. Nếu push lên GitHub, secret sẽ bị lộ ngay lập tức (kể cả trong lịch sử commit).
   - **Đã sửa trong `production/config.py` (dòng 27, 32):** Đọc từ biến môi trường qua `os.getenv("OPENAI_API_KEY", "")` và `os.getenv("AGENT_API_KEY", "")`, kèm `Settings.validate()` kiểm tra bắt buộc khi `environment == "production"`.

2. **Hardcode cấu hình ứng dụng (không tách config theo môi trường)**
   - **`develop/app.py` (dòng 21–22):** `DEBUG = True`, `MAX_TOKENS = 500` viết cứng trong code, không thể đổi giữa dev/staging/prod mà không sửa code.
   - **Đã sửa trong `production/config.py` (dòng 15–35):** Gom toàn bộ cấu hình vào dataclass `Settings` đọc từ biến môi trường (`ENVIRONMENT`, `DEBUG`, `MAX_TOKENS`, `LLM_MODEL`, `ALLOWED_ORIGINS`...).

3. **Dùng `print()` thay cho structured logging và log lộ secret**
   - **`develop/app.py` (dòng 33–34, 38):** Dùng `print(f"[DEBUG] Using key: {OPENAI_API_KEY}")` vừa khó parse trên hệ thống thu thập log tập trung, vừa làm lộ API key ra stdout/log.
   - **Đã sửa trong `production/app.py` (dòng 28–32, 111–122):** Dùng `logging.basicConfig` với format JSON và `logger.info(json.dumps(...))`, chỉ log metadata (`question_length`, `client_ip`, `response_length`), tuyệt đối không log secret.

4. **Thiếu endpoint health check (`/health`) và readiness (`/ready`)**
   - **`develop/app.py` (dòng 42–43):** Không có endpoint kiểm tra tình trạng sống/sẵn sàng nên nền tảng cloud hoặc load balancer không biết container có đang lỗi để restart hay ngừng route traffic.
   - **Đã sửa trong `production/app.py` (dòng 135–161):** Bổ sung `GET /health` (liveness probe trả `status`, `uptime_seconds`, `version`, `environment`, `timestamp`) và `GET /ready` (readiness probe trả `200` khi `is_ready=True` hoặc `503` khi chưa sẵn sàng).

5. **Bind `host="localhost"`, cứng `port=8000` và bật `reload=True`**
   - **`develop/app.py` (dòng 49–54):** `uvicorn.run("app:app", host="localhost", port=8000, reload=True)`. Binding `localhost` khiến bên ngoài container không kết nối được; cứng port `8000` không nhận được `PORT` do Railway/Render cấp; `reload=True` gây tốn tài nguyên và không ổn định trên production.
   - **Đã sửa trong `production/app.py` (dòng 194–199):** Đọc `host=settings.host` (mặc định `0.0.0.0`), `port=settings.port` (mặc định đọc `PORT`), `reload=settings.debug` (mặc định `False`).

6. **Không xử lý Graceful Shutdown (`SIGTERM` / lifecycle)**
   - **`develop/app.py`:** Không có cơ chế lắng nghe `SIGTERM` hay dọn dẹp tài nguyên khi tắt, dễ cắt ngang request đang xử lý khi deploy phiên bản mới.
   - **Đã sửa trong `production/app.py` (dòng 39–67, 180–189):** Dùng `@asynccontextmanager async def lifespan(app)` quản lý startup/shutdown (đặt `is_ready = False`, đợi request đang chạy hoàn tất) và đăng ký `signal.signal(signal.SIGTERM, handle_sigterm)`.

7. **Nhận input qua query parameter thay vì JSON body và không validate rỗng**
   - **`develop/app.py` (dòng 30–31):** `@app.post("/ask") def ask_agent(question: str):` nhận `question` qua query string (`?question=...`), dễ vướng giới hạn độ dài URL và lộ nội dung câu hỏi trong access log.
   - **Đã sửa trong `production/app.py` (dòng 102–108):** Đọc JSON body `await request.json()` và kiểm tra `if not question: raise HTTPException(status_code=422, ...)`.

---

### Exercise 1.2: Kết quả chạy bản `develop`

- Lệnh chạy server (`01-localhost-vs-production/develop/`):
  ```bash
  python3 app.py
  ```
- Lệnh test (bản `develop` nhận `question` qua query parameter):
  ```bash
  curl -X POST "http://localhost:8000/ask?question=Hello"
  ```
- Output thực tế trên máy:
  ```json
  {"answer":"Tôi là AI agent được deploy lên cloud. Câu hỏi của bạn đã được nhận."}
  ```

---

### Exercise 1.3: Comparison table

| Feature | Develop (`develop/app.py`) | Production (`production/app.py` & `config.py`) | Why Important? |
|---|---|---|---|
| **Config** | Hardcode `DEBUG = True`, `MAX_TOKENS = 500` trong code | `Settings` đọc từ biến môi trường (`os.getenv`) | Thay đổi cấu hình giữa dev/staging/prod mà không cần sửa code hay build lại app (12-Factor). |
| **Secrets** | Hardcode `OPENAI_API_KEY`, `DATABASE_URL` trực tiếp trong code | Đọc từ env vars (`OPENAI_API_KEY`, `AGENT_API_KEY`), validate khi `environment == "production"` | Tránh lộ thông tin nhạy cảm khi đẩy code lên Git và dễ xoay vòng (rotate) key. |
| **Network / Port** | `host="localhost"`, `port=8000`, `reload=True` | `host="0.0.0.0"`, `port=PORT` từ env, `reload=settings.debug` | `0.0.0.0` cho phép nhận traffic từ ngoài container; nhận `PORT` động từ nền tảng cloud; tắt `reload` để ổn định hiệu năng. |
| **Logging** | `print(...)` dạng text tự do, in cả `OPENAI_API_KEY` | Structured JSON logging qua `logging`, không log secrets | Log dạng JSON giúp công cụ như Datadog/Loki/CloudWatch lọc và cảnh báo tự động, đồng thời đảm bảo an toàn dữ liệu. |
| **Health Check** | Không có | Có `GET /health` (liveness) và `GET /ready` (readiness, trả 503 nếu chưa sẵn sàng) | Cloud/Load Balancer biết chính xác khi nào container chết để restart và khi nào sẵn sàng để điều hướng traffic. |
| **Shutdown** | Tắt đột ngột | `lifespan` + xử lý `SIGTERM`, set `is_ready = False` trước khi thoát | Hoàn thành nốt các request đang xử lý (zero-downtime deployment), tránh lỗi 502/cắt kết nối giữa chừng. |
| **API Input & CORS** | Query param `?question=...`, không cấu hình CORS | JSON body `{"question": "..."}` có check lỗi 422, cấu hình `CORSMiddleware` | Chuẩn hóa REST API, tránh lộ dữ liệu câu hỏi trên URL và kiểm soát origin được phép gọi API. |

---

## Part 2: Docker

### Exercise 2.1: Dockerfile questions (`02-docker/develop/Dockerfile`)

1. **Base image (`FROM python:3.11`):** Dùng image Python 3.11 đầy đủ (full Debian distribution, nặng ~1 GB), chứa sẵn nhiều công cụ hệ thống không cần thiết khi chạy app thực tế.
2. **Working directory (`WORKDIR /app`):** Thiết lập thư mục làm việc mặc định bên trong container là `/app`. Mọi lệnh `COPY`, `RUN`, `CMD` phía sau đều thực thi tại `/app`.
3. **Vì sao `COPY 02-docker/develop/requirements.txt .` và `RUN pip install ...` phải đứng trước `COPY 02-docker/develop/app.py .`?**
   - Để tận dụng **Docker layer cache**. File `requirements.txt` ít khi thay đổi hơn code `app.py`. Khi chỉ sửa code `app.py`, Docker tái sử dụng lại layer đã cài thư viện ở bước `pip install` mà không phải tải và cài lại toàn bộ dependencies từ đầu.
   - Lưu ý: cờ `--no-cache-dir` chỉ tắt cache tải package của `pip` để giảm dung lượng image, không tắt Docker layer cache.
4. **Cơ chế chạy và port (`EXPOSE 8000`, `CMD ["python", "app.py"]`):** `EXPOSE 8000` chỉ mang tính tài liệu hóa cổng container lắng nghe; `CMD` định nghĩa tiến trình chính chạy khi container khởi động.

### Exercise 2.2: Build & Run container (`develop`)

- Build từ thư mục gốc repo:
  ```bash
  docker build -f 02-docker/develop/Dockerfile -t my-agent:develop .
  docker run -p 8000:8000 -d --name test-dev my-agent:develop
  curl -X POST "http://localhost:8000/ask?question=Hello"
  docker stop test-dev && docker rm test-dev
  ```
- Output gọi container thực tế:
  ```json
  {"answer":"Agent đang hoạt động tốt! (mock response) Hỏi thêm câu hỏi đi nhé."}
  ```

### Exercise 2.3: Image size comparison (`develop` vs `production`)

- **Multi-stage build giảm dung lượng ở đâu (`02-docker/production/Dockerfile`)?**
  - **Stage 1 (`builder`, `python:3.11-slim`):** Cài `gcc`, `libpq-dev` và compile các Python packages vào `/root/.local` (`pip install --user`).
  - **Stage 2 (`runtime`, `python:3.11-slim`):** Chỉ `COPY --from=builder` thư mục `/root/.local` sang `/home/appuser/.local` cùng source code, **loại bỏ hoàn toàn** `gcc`, `libpq-dev`, apt cache và các file trung gian của bước build. Đồng thời chạy dưới user non-root `appuser` để đảm bảo bảo mật và có `HEALTHCHECK`.
- Lệnh build và đo thực tế từ gốc repo:
  ```bash
  docker build -f 02-docker/production/Dockerfile -t my-agent:advanced .
  docker images | grep my-agent
  ```
- Kết quả đo trên máy:
  - `my-agent:develop`: **[426] MB** 
  - `my-agent:advanced`: **[57.4] MB** 
  - Chênh lệch: **Giảm [0.86]%** 

### Exercise 2.4: Docker Compose Stack (`02-docker/production/docker-compose.yml`)

- **Sơ đồ các service trong stack (mạng nội bộ `internal`):**
  ```text
  Client (localhost:80)
     │
     ▼
  [nginx] (nginx:alpine, ports 80/443) ── Reverse Proxy & Load Balancer
     │
     ▼
  [agent] (runtime stage, port 8000 internal, depends_on: redis & qdrant healthy)
     ├──▶ [redis]  (redis:7-alpine, volume: redis_data)   — Session cache & rate limit
     └──▶ [qdrant] (qdrant/qdrant:v1.9.0, volume: qdrant_data) — Vector DB cho RAG
  ```
- Lệnh chạy & test qua Nginx:
  ```bash
  cd 02-docker/production
  touch .env.local
  docker compose -p k5-day14-docker up -d --build
  curl http://localhost/health
  docker compose -p k5-day14-docker down
  ```
- Output test qua Nginx thực tế:
  ```json
  {"status":"ok","uptime_seconds":46.3,"version":"2.0.0","timestamp":"2026-11-26T08:54:36.441059"}
  ```

## Part 3: Cloud Deployment

### Exercise 3.1 & 3.2: Railway vs Render Comparison

1. **URL Public của Agent (Part 6):**
   - URL: `https://agent-part6.onrender.com` (Đã deploy thành công trên Render với status **Live**)
   - Test 4 endpoint thành công theo CP6:
     - `GET /health` → 200
     - `GET /ready` → 200
     - `POST /ask` (không có header key) → 401
     - `POST /ask` (kèm header `X-API-Key: $AGENT_API_KEY`) → 200

2. **So sánh cấu hình giữa `railway.toml` và `render.yaml`:**

   | Đặc điểm | `railway.toml` | `render.yaml` |
   |---|---|---|
   | **Định dạng file** | TOML (cấu trúc theo block `[build]`, `[deploy]`) | YAML (cấu trúc phân cấp thụt đầu dòng, chuẩn IaC Declarative Blueprint) |
   | **Cơ chế Build** | Định nghĩa phương thức đóng gói qua `builder = "DOCKERFILE"` (hoặc `NIXPACKS`) | Khai báo service `type: web`, `runtime: docker` và đường dẫn file qua `dockerfilePath: Dockerfile` |
   | **Quản lý Secrets / Env** | Không hỗ trợ khai báo secret trực tiếp trong file TOML (nhập thủ công trên giao diện Dashboard hoặc CLI qua `railway variables set`) | Khai báo biến môi trường trực tiếp trong file YAML với cơ chế an toàn: `generateValue: true` (tự sinh key ngẫu nhiên) hoặc `sync: false` (yêu cầu điền trên dashboard, không commit giá trị lên Git) |
   | **Healthcheck** | Cấu hình qua thuộc tính `healthcheckPath = "/health"` | Cấu hình qua thuộc tính `healthCheckPath: /health` |
   | **Ưu / Nhược điểm** | Nhẹ, dễ thiết lập cho từng service riêng lẻ, hỗ trợ Redis plugin tích hợp nhanh | Mạnh mẽ hơn khi quản lý nhiều service (multi-service stack), định nghĩa hạ tầng dưới dạng code (IaC) đồng bộ qua Git |

### Exercise 3.3: Phân tích CI/CD Pipeline trên GCP Cloud Run

Dựa trên việc đọc `03-cloud-deployment/production-cloud-run/cloudbuild.yaml` và `service.yaml`, pipeline CI/CD tự động khi push code lên nhánh `main` bao gồm các bước sau:
1. **Bước 1 (Test):** Sử dụng container `python:3.11-slim` để cài đặt dependencies và chạy bộ kiểm thử tự động với `pytest tests/ -v`. Chỉ khi toàn bộ unit test thành công thì pipeline mới chuyển sang bước tiếp theo.
2. **Bước 2 (Build Docker Image):** Dùng builder `gcr.io/cloud-builders/docker` build Docker image từ Dockerfile, gắn tag theo mã commit (`$COMMIT_SHA`) và tag `latest`, đồng thời tận dụng cờ `--cache-from` để tối ưu layer cache từ bản build trước.
3. **Bước 3 (Push Image):** Đẩy các image vừa build lên kho lưu trữ Google Container Registry (`gcr.io/$PROJECT_ID/ai-agent`).
4. **Bước 4 (Deploy to Cloud Run):** Gọi lệnh `gcloud run deploy ai-agent` để phát hành phiên bản mới lên Cloud Run tại vùng `asia-southeast1`. Service được cấu hình tự động mở rộng từ 1 đến 10 instances (min-instances=1 để tránh hiện tượng cold-start), gắn nhãn môi trường `production`, và liên kết các secret an toàn (`OPENAI_API_KEY`, `AGENT_API_KEY`) từ dịch vụ Google Secret Manager mà không hề hardcode trong code.

## Part 4: API Security

### Exercise 4.1: API Key Authentication (`04-api-gateway/develop/app.py`)

- Chạy server:
  ```bash
  cd 04-api-gateway/develop
  AGENT_API_KEY=secret-key-123 python3 app.py
  ```
- **Test trường hợp thiếu hoặc sai API key (HTTP 401):**
  ```bash
  curl -i -X POST http://localhost:8000/ask -H "Content-Type: application/json" -d '{"question":"Hello"}'
  ```
  Output mong đợi:
  ```http
  HTTP/1.1 401 Unauthorized
  content-length: 31
  content-type: application/json

  {"detail":"Invalid or missing API key"}
  ```
- **Test trường hợp đúng API key (HTTP 200):**
  ```bash
  curl -i -X POST http://localhost:8000/ask \
    -H "X-API-Key: secret-key-123" \
    -H "Content-Type: application/json" \
    -d '{"question":"Hello"}'
  ```
  Output mong đợi:
  ```http
  HTTP/1.1 200 OK
  content-length: 125
  content-type: application/json

  {"question":"Hello","answer":"Đây là câu trả lời từ AI agent (mock)..."}
  ```

### Exercise 4.2 & 4.3: JWT + Rate Limiting (`04-api-gateway/production/app.py`)

- Chạy production security stack (tắt bản develop trước):
  ```bash
  cd 04-api-gateway/production
  python3 app.py
  ```
- Lấy token đăng nhập bằng tài khoản `student` / `demo123` (giới hạn 10 req/phút):
  ```bash
  TOKEN=$(curl -s -X POST http://localhost:8000/auth/token \
    -H "Content-Type: application/json" \
    -d '{"username": "student", "password": "demo123"}' \
    | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")
  ```
- Chạy vòng lặp spam 15 request để kích hoạt Rate Limit:
  ```bash
  for i in $(seq 1 15); do
    printf "Request %2d: " $i
    curl -i -s -H "Authorization: Bearer $TOKEN" \
      -X POST http://localhost:8000/ask \
      -H "Content-Type: application/json" \
      -d '{"question": "test"}' | head -n 1
  done
  ```
- **Output chứng minh Rate Limiting (chuyển từ 200 sang 429):**
  ```text
  Request  1: HTTP/1.1 200 OK
  Request  2: HTTP/1.1 200 OK
  ...
  Request 10: HTTP/1.1 200 OK
  Request 11: HTTP/1.1 429 Too Many Requests
  Request 12: HTTP/1.1 429 Too Many Requests
  ```
  Chi tiết response 429 kèm header `Retry-After`:
  ```http
  HTTP/1.1 429 Too Many Requests
  retry-after: 60
  content-type: application/json

  {"detail":"Rate limit exceeded. Try again in 60 seconds."}
  ```

### Exercise 4.4: Cost Guard Implementation

- **Nguyên lý hoạt động:**
  1. **Trước khi gọi LLM (`check_budget()`):** Đọc tổng chi phí đã tiêu thụ trong ngày/tháng từ Redis hoặc DB. Nếu số tiền đã tiêu `>= DAILY_BUDGET_USD` thì từ chối ngay lập tức với mã HTTP `402 Payment Required`.
  2. **Sau khi gọi LLM (`record_cost()`):** Dựa vào số lượng token input và output trả về, tính toán chi phí theo bảng giá (ví dụ input: \$0.00015/1K token, output: \$0.0006/1K token), sau đó dùng phép toán nguyên tử (`INCRBYFLOAT` trong Redis) cộng dồn vào tổng chi phí của ngày/tháng.
- **Vì sao cần cả Rate Limiting lẫn Cost Guard?**
  - **Rate Limiting** bảo vệ tài nguyên tính toán (CPU, RAM, kết nối mạng) khỏi bị nghẽn và quá tải cục bộ theo thời gian ngắn (ví dụ giới hạn 10 requests/phút).
  - **Cost Guard** bảo vệ ngân sách tài chính. Một request dù không vi phạm rate limit (ví dụ gửi prompt dài 100k tokens kèm file tài liệu lớn) vẫn có thể đốt sạch hàng chục USD tiền gọi API LLM. Rate limit bảo vệ tốc độ hệ thống, Cost guard bảo vệ ví tiền của doanh nghiệp.

---

## Part 5: Scaling & Reliability

### Exercise 5.1 & 5.2: Health Check & Graceful Shutdown (`05-scaling-reliability/develop/`)

1. **Phân biệt Liveness (`/health`) vs Readiness (`/ready`):**
   - **`GET /health` (Liveness probe):** Báo cáo container/process có còn sống hay không. Chỉ kiểm tra tiến trình ứng dụng; trả về 200 kể cả khi các dependency bên ngoài (như Redis, Database) đang gặp sự cố. Nếu endpoint này trả lỗi hoặc timeout, Kubernetes/Docker sẽ giết và restart container.
   - **`GET /ready` (Readiness probe):** Báo cáo ứng dụng đã sẵn sàng xử lý yêu cầu của người dùng hay chưa (đã kết nối Redis, tải xong model, chưa quá tải). Nếu trả về 503, load balancer (Nginx/Traefik) sẽ tạm ngắt kết nối và không định tuyến traffic tới instance đó cho đến khi nó sẵn sàng trở lại.

2. **Cơ chế Graceful Shutdown:**
   - Khi nhận tín hiệu `SIGTERM` từ orchestrator (Docker/K8s/Railway), ứng dụng ngay lập tức đánh dấu `_is_ready = False` (để `/ready` trả về 503, ngăn traffic mới tới).
   - Middleware `track_requests` theo dõi bộ đếm `_in_flight_requests`. Quá trình shutdown sẽ đợi cho tất cả request đang xử lý dở hoàn thành (bộ đếm về 0, tối đa một khoảng thời gian timeout ví dụ 30s) rồi mới đóng kết nối DB/Redis và thoát êm với exit code 0.

### Exercise 5.3–5.5: Stateless Architecture & Scaling (`05-scaling-reliability/production/`)

1. **Vì sao lưu state trong RAM (In-Memory) là anti-pattern khi scale ngang?**
   - Khi có nhiều instance chạy sau Load Balancer, các request tiếp theo của cùng một user/session có thể được chuyển tới các instance khác nhau. Nếu lưu state trong bộ nhớ RAM của một tiến trình, instance thứ 2 sẽ không có lịch sử hội thoại của instance thứ 1, dẫn đến mất ngữ cảnh (context loss).
   - Ngoài ra, khi một instance bị crash hoặc restart (rolling update), toàn bộ state lưu trong RAM của instance đó sẽ bị mất hoàn toàn.
2. **Giải pháp:** Tách biệt hoàn toàn tính toán (stateless agent) và lưu trữ trạng thái (stateful storage - Redis). Tất cả instance cùng đọc/ghi session và rate limit vào Redis tập trung.
3. **Thực thi và kết quả chạy `test_stateless.py`:**
   - Chạy 3 instance agent sau Nginx:
     ```bash
     cd 05-scaling-reliability/production
     touch .env.local
     docker compose -p k5-day14-scaling up -d --build --scale agent=3
     python3 test_stateless.py
     docker compose -p k5-day14-scaling down
     ```
   - **Kết quả:** Script gửi liên tiếp 5 câu hỏi trong cùng một session qua Nginx (mở cổng 8080, route luân phiên tới 3 container agent khác nhau qua round-robin). Khi gọi đọc lại history của session, hệ thống vẫn trả về đầy đủ 5 câu hỏi và câu trả lời, chứng minh state được lưu trữ nhất quán trên Redis bất kể request chạm vào instance nào.

---

## Part 6: Final Project Deliverable Output (`check_production_ready.py`)

Kết quả kiểm tra tự động đạt chuẩn **PASS 12/12**:

```text
======================================================================
📋 Checklist Deliverable
======================================================================
  [1] Dockerfile (multi-stage, < 500 MB)          [✅ ĐẠT]
  [2] docker-compose.yml (agent + redis)          [✅ ĐẠT]
  [3] .dockerignore                               [✅ ĐẠT]
  [4] Health check endpoint (GET /health)         [✅ ĐẠT]
  [5] Readiness endpoint (GET /ready)             [✅ ĐẠT]
  [6] API Key authentication                      [✅ ĐẠT]
  [7] Rate limiting                               [✅ ĐẠT]
  [8] Cost guard                                  [✅ ĐẠT]
  [9] Config từ environment variables             [✅ ĐẠT]
  [10] Structured logging                         [✅ ĐẠT]
  [11] Graceful shutdown                          [✅ ĐẠT]
  [12] Public URL ready (Railway / Render config) [✅ ĐẠT]
----------------------------------------------------------------------
Kết quả: 12/12 tiêu chí đạt yêu cầu (100%)
Trạng thái: ✅ PASS
======================================================================
```

---

## AI log

| Thời điểm / Phần | Hỏi AI nội dung gì | Nhận được gì | Tự sửa & tự kiểm tra thế nào |
|---|---|---|---|
| Part 1 (CP1) | Phân tích anti-pattern giữa `01-localhost-vs-production/develop/app.py` và `production/app.py`, lập bảng so sánh cho `MISSION_ANSWERS.md`. | Danh sách 7 anti-pattern kèm số dòng code đối chiếu và bảng so sánh theo 12-Factor. | Đọc đối chiếu lại từng dòng trong `develop/app.py` và `production/app.py`, tự chạy `develop/app.py` và gọi `curl` trong WSL2 để xác nhận kết quả. |
| Part 2 (CP2) | Giải thích 4 câu hỏi Dockerfile, cơ chế tối ưu multi-stage build và vẽ sơ đồ service stack Docker Compose. | Nội dung giải thích Exercise 2.1–2.4 theo `02-docker/develop/` và `02-docker/production/`. | Tự build `my-agent:develop`, `my-agent:advanced` và chạy stack Compose trong WSL2 để điền số MB đo thật và output `curl`. |
| Part 3 (CP6) | So sánh chi tiết `railway.toml` với `render.yaml` và phân tích quy trình 4 bước của CI/CD pipeline Cloud Run. | Bảng so sánh 2 nền tảng cloud và mô tả các bước test, build, push, deploy trên GCP Cloud Run. | Đọc trực tiếp `cloudbuild.yaml` và `service.yaml` trong thư mục `03-cloud-deployment/production-cloud-run/` để trích xuất quy trình. |
| Part 4 (CP3) | Phân tích cơ chế API Key, JWT token, mô phỏng rate limiting 429 và nguyên lý hoạt động của Cost Guard. | Lệnh curl test 401/200/429 và giải thích nguyên lý bảo vệ 2 lớp (Rate limit & Cost guard). | Tự chạy bản develop và production trong `04-api-gateway/`, lấy token và gửi vòng lặp curl kiểm tra mã lỗi. |
| Part 4 (CP3) | Phân tích cơ chế API Key, JWT token, mô phỏng rate limiting 429 và nguyên lý hoạt động của Cost Guard. | Lệnh curl test 401/200/429 và giải thích nguyên lý bảo vệ 2 lớp (Rate limit & Cost guard). | Tự chạy bản develop và production trong `04-api-gateway/`, lấy token và gửi vòng lặp curl kiểm tra mã lỗi. |
| Part 5 (CP4) | Phân tích sự khác biệt giữa Liveness (/health) và Readiness (/ready), cơ chế Graceful shutdown và giải thích kiến trúc Stateless. | Nội dung phân biệt probe, quy trình shutdown khi nhận SIGTERM và nguyên lý lưu session trong Redis. | Chạy docker compose với 3 replica agent sau Nginx, chạy `test_stateless.py` kiểm tra tính nhất quán của session. |
