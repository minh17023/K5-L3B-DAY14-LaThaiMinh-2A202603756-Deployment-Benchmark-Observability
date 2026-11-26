# Hướng dẫn làm bài Day 14 — Deployment, Benchmark & Observability (Lớp K5)

Tài liệu này tổng hợp lộ trình làm bài từ đầu đến cuối cho bài lab **Day 14 (Cá nhân)** theo đúng quy định của lớp K5, giúp bạn tránh các lỗi thường gặp và đạt tối đa điểm theo Rubric.

> **Mục tiêu điểm số:** Tổng thô **120 điểm** (quy đổi thang 100: `Tổng thô × 100 / 120`, đạt từ 70/100 tức 84/120).  
> **Trọng tâm lớn nhất:** **Part 6 (`06-lab-complete/`) chiếm 60/120 điểm** — luôn ưu tiên hoàn thành phần này trước nếu thiếu thời gian.

---

## 0. Luật bắt buộc & Lưu ý sống còn

1. **Môi trường Windows:** Bắt buộc chạy Python trong **WSL2** (có tích hợp Docker Desktop WSL2). Nếu chạy Python trực tiếp trên Windows hoặc Git Bash, script chấm không gửi được tín hiệu `SIGTERM` → tiêu chí Graceful shutdown luôn fail (`⚠️`) và không bao giờ đạt `PASS 12/12`.
   - Kiểm tra nhanh trong terminal làm bài:
     ```bash
     python3 -c "import os; print(os.name)"
     # Phải in ra: posix
     ```
2. **Không được sửa:**
   - `06-lab-complete/check_production_ready.py` (sửa file này → **0 điểm Part 6**).
   - `06-lab-complete/benchmark-observability/develop/eval/golden_dataset.jsonl`.
3. **Bảo mật & Secret:**
   - **Tuyệt đối không commit** file `.env`, key thật, hoặc token deploy (kể cả trong lịch sử git → bị **−10 điểm**). Chỉ commit `.env.example`.
   - Không ghi email, số điện thoại cá nhân vào bài.
4. **Dùng AI:** Được phép dùng AI hỗ trợ nhưng phải ghi lại vào mục **AI log** ở cuối file `MISSION_ANSWERS.md` (hỏi gì, nhận gì, tự sửa/kiểm tra thế nào). Không bịa số liệu đo đạc.
5. **Tên & Trạng thái Repo:**
   - Repo phải ở chế độ **Public** để Lab Coach chấm được.
   - Tên repo đúng chuẩn: `K5-L3B-DAY14-HoVaTen-MSSV-Deployment-Benchmark-Observability` (họ tên viết liền không dấu).

---

## 1. Cấu trúc bài nộp chuẩn ở thư mục gốc

Trước khi nộp, repo của bạn phải có đầy đủ các file và thư mục sau:

```text
K5-L3B-DAY14-HoVaTen-MSSV-Deployment-Benchmark-Observability/
├── MISSION_ANSWERS.md          # Câu trả lời Part 1–5 + output check_production_ready.py + AI log
├── DEPLOYMENT.md               # URL public của Part 6, lệnh curl test, biến môi trường
├── BENCHMARK_REPORT.md         # Báo cáo Part 7 (copy từ BENCHMARK_REPORT_TEMPLATE.md rồi điền)
├── reports/                    # Part 7 — JSON của load_test.py và run_eval.py
│   ├── load_v2_c1.json
│   ├── load_v2_c10.json
│   ├── load_v2_c50.json
│   ├── load_v2_c100.json
│   ├── load_v2_slow_0.json
│   ├── load_v2_slow_0.03.json
│   ├── load_v2_slow_0.1.json
│   ├── eval_v1.json
│   ├── eval_v2.json
│   └── eval_v2_fixed.json
├── benchmark-results/          # Part 7 — CSV xuất từ Locust headless
│   ├── scale_1_stats.csv
│   └── scale_3_stats.csv
├── screenshots/                # Đủ 7 ảnh chụp
│   ├── dashboard.png           # Part 3/6: dashboard Railway/Render
│   ├── running.png             # Part 3/6: logs/service đang chạy trên cloud
│   ├── test.png                # Part 3/6: output 4 lệnh curl tự kiểm
│   ├── grafana-dashboard.png   # Part 7: Grafana có tải
│   ├── jaeger-slow-trace.png   # Part 7: 1 trace chậm trong Jaeger
│   ├── jaeger-error-trace.png  # Part 7: 1 trace lỗi trong Jaeger
│   └── prometheus-alert-firing.png  # Part 7: trang Alerts thấy >= 2 alert đang firing
└── 06-lab-complete/            # Part 6: hoàn thành mọi TODO, đạt PASS 12/12
```

---

## 2. Lộ trình thực hiện từng bước (CP0 → CP8)

### CP0 — Setup môi trường (10 phút)
1. Kiểm tra công cụ trong WSL2:
   ```bash
   python3 --version        # Cần 3.11+
   docker --version
   docker compose version
   docker run --rm hello-world
   ```
2. Tạo sẵn các file tài liệu ở gốc repo (có thể tạo dần khi làm tới từng phần):
   - `MISSION_ANSWERS.md`
   - Tạo thư mục `screenshots/`

---

### CP1 — Part 1: Localhost vs Production (8 điểm · ~20 phút)
Làm trong `01-localhost-vs-production/`, chỉ cần chạy và quan sát, **không cần viết lại code mẫu**.
1. Đọc `01-localhost-vs-production/develop/app.py` và `01-localhost-vs-production/production/app.py`.
2. Chạy thử bản `develop`:
   - Lưu ý: bản `develop` nhận `question` qua **query parameter**, không phải JSON body:
     ```bash
     curl -X POST "http://localhost:8000/ask?question=Hello"
     ```
   - Tắt server cũ (`Ctrl+C`) trước khi bật bản `production` (trùng cổng 8000).
3. Ghi vào `MISSION_ANSWERS.md` mục **Part 1**:
   - Liệt kê **ít nhất 5 anti-pattern** trong bản `develop` (kèm dòng code cụ thể mà `production` đã sửa, ví dụ: hardcode secret, thiếu health check, thiếu graceful shutdown, log plain text, không đọc env...).
   - Dán kết quả gọi thử bản `develop`.
   - Lập bảng so sánh `Develop` vs `Production` kèm cột giải thích tại sao quan trọng.

---

### CP2 — Part 2: Docker (8 điểm · ~30 phút)
Làm với thư mục `02-docker/`.
1. **Build image từ thư mục gốc repo** (không `cd` vào `02-docker/` vì Dockerfile `COPY` tính từ root):
   ```bash
   docker build -f 02-docker/develop/Dockerfile -t my-agent:develop .
   docker build -f 02-docker/production/Dockerfile -t my-agent:advanced .
   ```
2. Chạy container thử nghiệm (nhớ tắt container cũ trước khi chạy cái mới trên cổng 8000), kiểm tra dung lượng bằng `docker images`:
   - Ghi lại **số MB thật** trên máy bạn cho `my-agent:develop` và `my-agent:advanced`, tính `% chênh lệch`.
3. Chạy stack Docker Compose ở `02-docker/production/`:
   - **Bắt buộc** tạo file `.env.local` trống trước khi chạy:
     ```bash
     cd 02-docker/production
     touch .env.local
     docker compose -p k5-day14-docker up -d --build
     ```
   - Test gọi qua Nginx (cổng theo cấu hình compose), xong thì `docker compose -p k5-day14-docker down`.
4. Ghi vào `MISSION_ANSWERS.md` mục **Part 2**:
   - Trả lời 4 câu hỏi ở Exercise 2.1 (base image, workdir, vì sao `COPY requirements.txt` đứng trước `COPY . .`, multi-stage giảm dung lượng ở đâu).
   - Kết quả gọi container + bảng kích thước image + sơ đồ các service trong stack 2.4 và kết quả test qua Nginx.

---

### CP3 — Part 4: API Security (8 điểm · ~25 phút)
Làm trong `04-api-gateway/`. *(Lưu ý: Part 3 Cloud Deployment được dời xuống CP6 để deploy luôn agent Part 6).*
1. **Bản `develop` (Exercise 4.1):**
   ```bash
   cd 04-api-gateway/develop
   AGENT_API_KEY=secret-key-123 python3 app.py
   ```
   Test với `curl -i` cho trường hợp thiếu/sai key (`401`) và đúng key (`200`). Xong tắt server (`Ctrl+C`).
2. **Bản `production` (Exercise 4.2 – 4.4):**
   - Cài `requirements.txt` trong `04-api-gateway/production/` và chạy app.
   - Lấy JWT token tại `POST /auth/token` với tài khoản **`student` / `demo123`** (tài khoản này giới hạn 10 req/phút).
   - Dùng token vừa lấy chạy vòng lặp `curl -i` (ví dụ 15 lần) để kích hoạt rate limit **`429`**.
3. Ghi vào `MISSION_ANSWERS.md` mục **Part 4**:
   - Dán output `curl -i` cho thấy rõ mã HTTP `401`, `200`, `429` (**nhớ che token/key** trước khi dán).
   - Giải thích cách hoạt động của **Cost Guard** (vì sao cần cả rate limit lẫn cost guard).

---

### CP4 — Part 5: Scaling & Reliability (8 điểm · ~20 phút)
Làm trong `05-scaling-reliability/`.
1. Đọc/chạy nhanh bản `develop/` (hiểu `/health` liveness vs `/ready` readiness và graceful shutdown).
2. Chạy stack `production/`:
   ```bash
   cd 05-scaling-reliability/production
   touch .env.local
   docker compose -p k5-day14-scaling up -d --build --scale agent=3
   python3 test_stateless.py
   ```
   - Lưu ý: stack này mở cổng **`8080`**, endpoint là **`POST /chat`**.
   - Xong việc nhớ dọn dẹp: `docker compose -p k5-day14-scaling down`.
3. Ghi vào `MISSION_ANSWERS.md` mục **Part 5**:
   - Phân biệt `/health` và `/ready`.
   - Giải thích vì sao lưu state trong RAM sẽ hỏng khi scale nhiều instance, và dán + giải thích kết quả chạy `test_stateless.py`.

---

### CP5 — Part 6: Final Project (60 điểm · ~60 phút) 🔥
Làm trực tiếp trong `06-lab-complete/`. Mục tiêu duy nhất: **`python3 check_production_ready.py` báo `PASS 12/12`**.

#### Thứ tự hoàn thiện các file TODO (từ dễ đến khó):
1. **`app/config.py`**:
   - Dùng `os.getenv(...)` đọc đủ: `PORT` (8000), `ENVIRONMENT` ("development"), `AGENT_API_KEY` (""), `REDIS_URL` (""), `RATE_LIMIT_PER_MINUTE` (10), `DAILY_BUDGET_USD` (1.0) / `MONTHLY_BUDGET_USD`. Không hardcode secret.
2. **`.env.example`**:
   - Liệt kê đầy đủ tên các biến môi trường trên với giá trị mẫu an toàn.
3. **`app/main.py` — Structured logging + `/health`**:
   - Viết custom `logging.Formatter` xuất ra 1 dòng JSON hợp lệ (`json.dumps(...)`) cho mỗi log của app (ví dụ `ts`, `lvl`, `event`, `path`, `status`, `ms`).
   - Thêm `GET /health` luôn trả HTTP `200` (`{"status": "ok"}`) khi process còn sống, kể cả khi Redis chết.
4. **`app/auth.py` — `verify_api_key`**:
   - Dùng `APIKeyHeader(name="X-API-Key", auto_error=False)`.
   - So sánh với `settings.agent_api_key` (dùng `hmac.compare_digest` hoặc kiểm tra rỗng). Nếu thiếu hoặc sai → raise `HTTPException(status_code=401, detail=...)` (phải là **401**, không phải 403/422).
5. **`app/redis_client.py` + `GET /ready`**:
   - Tạo Redis client từ `settings.redis_url` (lưu ý: **không** ping Redis ở module-level khi import, để container vẫn khởi động được khi chưa có Redis). Nếu `redis_url` rỗng thì xử lý an toàn.
   - `redis_healthy()` thực hiện `ping()`, bắt exception và trả về `False` nếu lỗi.
   - Trong `app/main.py`, `GET /ready` kiểm tra `redis_healthy()`: `True` → `200`, `False` → `503`.
6. **`app/rate_limiter.py` — `check_rate_limit(key: str)`**:
   - Dùng Redis Sorted Set (`ZREMRANGEBYSCORE` → `ZCARD` → `ZADD` → `EXPIRE` 60s) để đếm số request trong cửa sổ 60s cho mỗi API key.
   - Nếu `count >= settings.rate_limit_per_minute` → raise `HTTPException(status_code=429, detail=..., headers={"Retry-After": "60"})`.
7. **`app/cost_guard.py` — `check_budget()` & `record_cost()`**:
   - Lưu tổng chi phí vào Redis (ví dụ key theo ngày hoặc tháng `cost:daily:YYYY-MM-DD`).
   - `check_budget()`: đọc tổng chi phí hiện tại từ Redis; nếu `>= settings.daily_budget_usd` → raise `HTTPException(status_code=402, detail=...)`.
   - `record_cost(input_tokens, output_tokens)`: tính tiền theo `PRICE_INPUT_PER_1K` và `PRICE_OUTPUT_PER_1K`, dùng `INCRBYFLOAT` cộng vào Redis.
   - Nối đủ `Depends(verify_api_key)`, `check_rate_limit`, `check_budget`, `llm_ask`, `record_cost` vào `POST /ask` (đảm bảo input lỗi trả 4xx rõ ràng, không lộ stack trace).
8. **Graceful shutdown (`app/main.py`)**:
   - Dùng `lifespan` của FastAPI hoặc signal handler đúng chuẩn (nếu tự hook `SIGTERM`, phải gọi lại handler gốc của uvicorn) để request đang xử lý kịp trả `200`, đóng Redis client gọn gàng và thoát với exit code `0` trong `< 10s`.
9. **`Dockerfile` & `.dockerignore`**:
   - `.dockerignore`: loại trừ `.env`, `__pycache__`, `*.pyc`, `venv`, `.venv`, `.git`.
   - `Dockerfile`: **multi-stage** (`builder` cài pip wheel/packages, `runtime` dùng `python:3.11-slim`), tạo **user non-root** (vd `appuser`), có `HEALTHCHECK`, cài/copy nhẹ để tổng image **< 500 MB**, `CMD` chạy `uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}` (dạng shell hoặc entrypoint để nhận `$PORT` và uvicorn là PID 1, dùng `exec uvicorn ...`).
10. **`docker-compose.yml`**:
    - Service `agent` (build `.`) + service `redis` (`image: redis:7-alpine`).
    - `agent` có `REDIS_URL=redis://redis:6379/0` và `depends_on` trỏ tới `redis`.
11. **`railway.toml` hoặc `render.yaml`**:
    - `railway.toml`: `builder = "DOCKERFILE"`, `healthcheckPath = "/health"`.
    - `render.yaml`: `type: web`, `healthCheckPath: /health`, secret dùng `sync: false` hoặc `generateValue: true`.

#### Kiểm tra Part 6:
Chạy từ `06-lab-complete/`:
```bash
pip install -r requirements.txt
python3 check_production_ready.py --static-only   # kiểm tra nhanh cấu trúc
python3 check_production_ready.py --skip-docker   # test logic API + Redis nhanh
python3 check_production_ready.py                 # chấm đầy đủ 12/12 (bắt buộc PASS 12/12)
```
Dán phần **"📋 Checklist Deliverable"** từ output `PASS 12/12` vào `MISSION_ANSWERS.md`.

---

### CP6 — Part 3: Cloud Deployment (8 điểm + 10 điểm Deployment của Part 6 · ~25 phút)
Deploy chính thư mục **`06-lab-complete/`** lên **Railway** hoặc **Render** (chọn 1 nền tảng chính).
1. **Deploy lên Railway (khuyên dùng nếu nhanh):**
   - Tạo project trên Railway, thêm service **Redis**.
   - Deploy thư mục `06-lab-complete/` (`cd 06-lab-complete && railway up`).
   - Trên Railway Dashboard, set biến môi trường cho service agent:
     - `AGENT_API_KEY`: key tự đặt (ví dụ chuỗi ngẫu nhiên)
     - `REDIS_URL`: tham chiếu tới Redis service trên Railway
     - `ENVIRONMENT=production`
2. **Kiểm tra public URL & chụp ảnh:**
   Đặt `BASE="https://<your-app>.up.railway.app"` và `AGENT_API_KEY="<key-cua-ban>"`, chạy 4 lệnh sau và chụp màn hình lưu vào `screenshots/test.png`:
   ```bash
   curl -sS -o /dev/null -w '%{http_code}\n' "$BASE/health"     # 200
   curl -sS -o /dev/null -w '%{http_code}\n' "$BASE/ready"      # 200
   curl -sS -o /dev/null -w '%{http_code}\n' -X POST "$BASE/ask" -H 'Content-Type: application/json' -d '{"question":"Hello"}'   # 401
   curl -sS -o /dev/null -w '%{http_code}\n' -X POST "$BASE/ask" -H 'Content-Type: application/json' -H "X-API-Key: $AGENT_API_KEY" -d '{"question":"Hello"}'   # 200
   ```
   Chạy thêm lệnh chấm public URL:
   ```bash
   python3 check_production_ready.py --public-url "$BASE"
   ```
   Chụp thêm `screenshots/dashboard.png` và `screenshots/running.png`.
3. **Điền `DEPLOYMENT.md`** ở gốc repo (theo mẫu trong `DAY14_DELIVERY_CHECKLIST.md` mục 3).
4. **Lấy trọn 8 điểm Part 3 trong `MISSION_ANSWERS.md`:**
   - URL public của agent Part 6 (4đ).
   - So sánh `railway.toml` và `render.yaml` khác nhau ở đâu, vì sao (3đ).
   - Đọc `03-cloud-deployment/production-cloud-run/cloudbuild.yaml` và `service.yaml`, viết **3–5 dòng** mô tả các bước của pipeline CI/CD trên Cloud Run (1đ — không cần deploy GCP).

---

### CP7 — Part 7 Bước 1: Benchmark local (9 điểm · ~45 phút)
Làm trong `06-lab-complete/benchmark-observability/develop/`.
1. Từ **gốc repo**, copy mẫu báo cáo (chỉ chạy 1 lần):
   ```bash
   cp -n 06-lab-complete/benchmark-observability/BENCHMARK_REPORT_TEMPLATE.md BENCHMARK_REPORT.md
   ```
2. Bật **agent v1** ở cổng `8001` và **agent v2** ở cổng `8002` (theo hướng dẫn trong `06-lab-complete/benchmark-observability/README.md`).
3. **Load test 4 mức concurrency** trên agent v2 (chạy trong `develop/`):
   ```bash
   cd 06-lab-complete/benchmark-observability/develop
   mkdir -p reports
   for c in 1 10 50 100; do
     python3 load_test.py --url http://localhost:8002 --requests 300 --concurrency "$c" --out "reports/load_v2_c${c}.json"
   done
   ```
4. **So sánh `MOCK_SLOW_RATE`:**
   Lần lượt tắt và bật lại agent v2 với `MOCK_SLOW_RATE=0`, `MOCK_SLOW_RATE=0.03`, `MOCK_SLOW_RATE=0.1`. Mỗi lần chạy:
   ```bash
   python3 load_test.py --url http://localhost:8002 --requests 300 --concurrency 20 --out reports/load_v2_slow_0.json
   # (đổi tên file tương ứng 0.03 và 0.1)
   ```
5. **Eval & Quality Gate (Exercise 7.3):**
   - Chạy eval trên v1 và v2:
     ```bash
     python3 eval/run_eval.py --url http://localhost:8001 --out reports/eval_v1.json
     python3 eval/run_eval.py --url http://localhost:8002 --out reports/eval_v2.json
     ```
   - Mở `develop/utils/mock_llm.py`, bổ sung/sửa `KNOWLEDGE_BASE` để khắc phục các câu sai của v2 (**không** sửa `golden_dataset.jsonl`).
   - **Tắt và bật lại agent v2** để nạp code mới, rồi chạy eval cuối:
     ```bash
     python3 eval/run_eval.py --url http://localhost:8002 --min-accuracy 1.0 --baseline reports/eval_v2.json --out reports/eval_v2_fixed.json
     ```
     Đảm bảo in ra `Quality gate ... ✅ PASS` (23/23, không regression).
6. Điền các bảng tương ứng vào `BENCHMARK_REPORT.md` và giải thích cách dùng exit code của `run_eval.py` trong CI để chặn merge.

---

### CP8 — Part 7 Bước 2: Observability stack & Đóng gói (11 điểm · làm sau lab, trước deadline)
Làm trong `06-lab-complete/benchmark-observability/production/`.
1. Bật stack và chạy Locust **headless** để xuất file CSV (luôn dùng `-p k5-day14-observability`):
   ```bash
   cd 06-lab-complete/benchmark-observability/production
   docker compose -p k5-day14-observability up -d --build --scale agent=1
   docker compose -p k5-day14-observability run --rm locust -f /mnt/locust/locustfile.py --host http://nginx \
     --headless -u 100 -r 10 -t 2m --csv /mnt/results/scale_1

   docker compose -p k5-day14-observability up -d --scale agent=3
   docker compose -p k5-day14-observability run --rm locust -f /mnt/locust/locustfile.py --host http://nginx \
     --headless -u 100 -r 10 -t 2m --csv /mnt/results/scale_3
   ```
2. **Thu thập bằng chứng trước khi tắt stack:**
   - Mở **Grafana** khi đang có tải → chụp `screenshots/grafana-dashboard.png`, trả lời Exercise 7.4 vào `BENCHMARK_REPORT.md`.
   - Mở **Jaeger**:
     - Tìm 1 trace chậm → chụp `screenshots/jaeger-slow-trace.png` (ghi tên span chậm nhất + số ms).
     - Tìm 1 trace lỗi → chụp `screenshots/jaeger-error-trace.png`.
     - Lấy `trace_id` của trace chậm, chạy `docker compose -p k5-day14-observability logs agent | grep <trace_id>` và chép dòng log JSON khớp vào `BENCHMARK_REPORT.md`.
   - Mở **Prometheus → Alerts**: làm kích hoạt ít nhất **2 alert cùng firing** (ghi lại thời gian từ lúc tạo sự cố tới lúc firing), chụp 1 ảnh lưu là `screenshots/prometheus-alert-firing.png`.
3. **Dọn dẹp stack:**
   ```bash
   docker compose -p k5-day14-observability down -v
   ```
4. **Copy file report ra gốc repo** (từ thư mục gốc):
   ```bash
   mkdir -p reports benchmark-results
   cp -r 06-lab-complete/benchmark-observability/develop/reports/. reports/
   cp -r 06-lab-complete/benchmark-observability/production/benchmark-results/. benchmark-results/
   ```

---

## 3. Checklist tự kiểm tra trước khi push & nộp link LMS

- [ ] Repo tên đúng mẫu `K5-L3B-DAY14-HoVaTen-MSSV-Deployment-Benchmark-Observability` và đang để **Public** (thử mở bằng tab ẩn danh).
- [ ] `cd 06-lab-complete && python3 check_production_ready.py` báo **`PASS 12/12`** (đủ 12 dấu ✅, không có ⚠️ hay ❌).
- [ ] `MISSION_ANSWERS.md` đủ Part 1–5 + Checklist Deliverable của Part 6 + AI log.
- [ ] `DEPLOYMENT.md` có URL public còn sống (4 lệnh curl CP6 trả về `200`, `200`, `401`, `200`).
- [ ] `BENCHMARK_REPORT.md` điền đủ, số liệu **khớp 100%** với các file trong `reports/` và `benchmark-results/`.
- [ ] Đủ 7 ảnh trong `screenshots/`.
- [ ] Kiểm tra không lộ secret trong lịch sử git:
  ```bash
  git log --all --oneline -- '*.env' '.env'
  # Không được in ra bất kỳ dòng nào
  ```
- [ ] Nộp link GitHub repo lên LMS trước **23h59 (GMT+7)**.
