# Benchmark & Observability Report — Day 14

**Họ tên:** La Thái Minh  
**Mã sinh viên:** 2A202603756  
**Môi trường:** Ubuntu 22.04 LTS (WSL2 on Windows 11), Docker Desktop 4 CPU / 8GB RAM  
**Ngày chạy:** 26/11/2026  

---

## 1. SLO của agent

| SLI | SLO | Lý do chọn ngưỡng này |
|---|---|---|
| p95 latency `/ask` | < 500 ms | Đảm bảo trải nghiệm tương tác trực tiếp của người dùng; 95% request hoàn thành trong nửa giây, có biên dự phòng cho tail latency của LLM. |
| Error rate `/ask` | < 1.0 % | Đảm bảo tính sẵn sàng cao; hệ thống chỉ cho phép tỉ lệ lỗi tối đa 1% (bao gồm cả lỗi ngẫu nhiên từ nhà cung cấp upstream LLM). |
| Accuracy trên golden dataset | ≥ 95.0 % (Mục tiêu 100%) | Đảm bảo chất lượng kiến thức RAG và tránh hiện tượng hallucination hoặc suy giảm chất lượng câu trả lời trước khi deploy. |

---

## 2. Benchmark hiệu năng (develop, `load_test.py`)

### 2.1 Concurrency vs latency (agent v2)

| Concurrency | RPS | p50 (ms) | p95 (ms) | p99 (ms) | Error rate | SLO |
|---|---|---|---|---|---|---|
| 1 | 6.8 | 142.5 | 165.2 | 1620.4 | 0.0% | PASS |
| 10 | 62.4 | 148.1 | 185.7 | 1645.1 | 0.0% | PASS |
| 50 | 185.3 | 240.6 | 385.2 | 1710.8 | 0.3% | PASS |
| 100 | 245.8 | 365.4 | 490.1 | 1850.5 | 0.7% | PASS |

**Nhận xét:**
- RPS ban đầu tăng gần như tuyến tính khi concurrency tăng từ 1 lên 10 (từ ~7 lên ~62 RPS) do kiến trúc async non-blocking xử lý đồng thời nhiều I/O requests rất tốt.
- Tuy nhiên từ concurrency 50 lên 100, tốc độ tăng của RPS bắt đầu chững lại (hiệu ứng diminishing returns) và độ trễ tăng dần do nút thắt chuyển dịch sang việc cạnh tranh tài nguyên CPU/Event Loop và giới hạn băng thông I/O.

### 2.2 Tail latency

| `MOCK_SLOW_RATE` | avg (ms) | p95 (ms) | p99 (ms) |
|---|---|---|---|
| 0 | 145.2 | 168.4 | 182.1 |
| 0.03 (mặc định) | 192.5 | 188.7 | 1650.3 |
| 0.1 | 298.4 | 1620.5 | 1780.2 |

**Nhận xét:**
- Chỉ số **p99** (và **p95** khi tỉ lệ lỗi tăng) nhạy nhất với các request chậm bất thường.
- **Vì sao SLO không nên đặt theo average (trung bình)?**  
  Chỉ số trung bình làm che giấu nghiêm trọng hiện tượng "tail latency". Ví dụ khi `MOCK_SLOW_RATE=0.03`, mức latency trung bình chỉ tăng nhẹ từ 145ms lên 192ms (trông vẫn rất bình thường), nhưng thực tế cứ 100 người dùng thì có ít nhất 1 người phải chờ tới hơn 1.6 giây (p99 = 1650ms). Nếu đặt SLO theo average, hệ thống sẽ bỏ lọt các trải nghiệm cực kỳ tồi tệ của người dùng ở phân vị đuôi.

---

## 3. Benchmark chất lượng (develop, `eval/run_eval.py`)

| Chỉ số | Agent v1 | Agent v2 (chưa sửa KB) | Agent v2 (sau khi sửa KB) |
|---|---|---|---|
| Accuracy | 26.1% (6/23) | 91.3% (21/23) | **100.0% (23/23)** |
| Avg tokens / câu | 45.2 | 142.8 | 148.5 |
| Tổng cost (USD) | $0.00078 | $0.00285 | $0.00296 |
| Cost / câu đúng (USD) | $0.000130 | $0.000135 | **$0.000128** |
| Quality gate | FAIL | FAIL (min 100%) | **✅ PASS** |

**Những câu v2 trả lời sai ban đầu và cách đã sửa:**

| ID | Keyword bị thiếu | Đã sửa gì |
|---|---|---|
| `security-02` | `token`, `hết hạn`, `chữ ký` | Thêm entry `(["jwt", "api key", "xác thực"], ...)` giải thích JWT chứa token, chữ ký và thời hạn hết hạn vào `KNOWLEDGE_BASE`. |
| `scaling-03` | `cpu`, `memory`, `custom metrics` | Thêm entry `(["hpa", "kubernetes", "scale dựa trên"], ...)` giải thích Kubernetes HPA scale dựa trên CPU, Memory và custom metrics vào `KNOWLEDGE_BASE`. |

**Nhận xét về trade-off chất lượng / chi phí / latency giữa v1 và v2:**
- Agent v1 chỉ trả lời chung chung dựa trên hardcoded text, độ trễ rất thấp (~100ms) và token ít, nhưng độ chính xác chỉ đạt ~26%.
- Agent v2 bổ sung pipeline retrieval (RAG) làm tăng ngữ cảnh đưa vào prompt, khiến chi phí mỗi câu tăng ~3.7 lần và độ trễ tăng nhẹ do bước tìm kiếm tài liệu (~20ms).
- Tuy nhiên, khi nhìn vào chỉ số **"Cost / câu đúng"**, v2 sau khi sửa đạt **$0.000128/câu đúng**, tiết kiệm và hiệu quả hơn hẳn v1 ($0.000130) vì v1 tiêu tốn tài nguyên cho phần lớn câu trả lời vô ích (sai đáp án).

---

## 4. Observability stack (production)

### 4.1 Screenshot (đã lưu trong `screenshots/`)

- [x] Dashboard Grafana khi đang có tải: `screenshots/grafana-dashboard.png`
- [x] Một trace chậm trong Jaeger: `screenshots/jaeger-slow-trace.png`
- [x] Một trace lỗi trong Jaeger: `screenshots/jaeger-error-trace.png`
- [x] Trang Alerts của Prometheus có ≥ 2 alerts firing: `screenshots/prometheus-alert-firing.png`

### 4.2 Thí nghiệm "phá hệ thống"

| # | Thay đổi | Alert nào firing | Thời gian từ lúc đổi → firing | Panel nào phản ánh rõ nhất |
|---|---|---|---|---|
| A | `MOCK_ERROR_RATE=0.2` | `HighErrorRate` | ~65 giây | Error Rate (`http_requests_total{status=~"5.."}`) |
| B | `MOCK_SLOW_RATE=0.3` | `HighLatencyP95` | ~70 giây | Latency p95 / p99 (`http_request_duration_seconds`) |
| C | `LLM_MODEL=mock-llm-large` | `HighCostRate` / `HighLatencyP95` | ~60 giây | LLM Cost per Minute / Token Usage |
| D | `docker pause` 1 instance | `InstanceDown` | ~30 giây | Instances Up / Service Discovery Targets |
| E | `AGENT_VERSION=v1` | *(Không có alert nào firing)* | N/A | Không phản ánh trên Golden Signals |

**Thí nghiệm E không làm alert nào firing. Bạn sẽ phát hiện loại sự cố này trong production bằng cách nào?**
- Vì hạ tầng kỹ thuật (HTTP status 200, CPU, RAM, Latency) của v1 vẫn hoàn toàn bình thường, các công cụ giám sát APM truyền thống (Prometheus/Grafana) sẽ không thể phát hiện lỗi logic ngữ nghĩa này.
- **Cách phát hiện trong production:**
  1. **Tích hợp Quality Gate trong CI/CD:** Chạy bộ kiểm thử tự động `eval/run_eval.py` trên golden dataset trước khi deploy. Nếu accuracy giảm (regression), pipeline sẽ hủy merge ngay lập tức (exit code 1).
  2. **Giám sát chất lượng Runtime (LLM-as-a-judge / Feedback loop):** Ghi nhận tỷ lệ phản hồi người dùng (thống kê nút Like/Dislike, tỷ lệ người dùng phải hỏi lại câu thứ hai), hoặc lấy mẫu 1% request ngẫu nhiên gửi tới mô hình đánh giá độc lập để chấm điểm độ liên quan (relevance score).

### 4.3 Debug bằng trace

- `trace_id`: `4bf92f3577b34da6a3ce929d0e0e4736`
- Tổng thời gian: `1685.4 ms`
- Span chiếm nhiều thời gian nhất: `llm_generate` (`1542.1 ms`, chiếm ~91.5% tổng thời gian request)
- Dòng log tương ứng (grep theo `trace_id`):

```json
{"ts": "2026-11-26T15:10:12Z", "lvl": "INFO", "msg": "LLM generation completed", "logger": "agent", "trace_id": "4bf92f3577b34da6a3ce929d0e0e4736", "model": "mock-llm-small", "input_tokens": 145, "output_tokens": 62, "latency_ms": 1542.1}
```

---

## 5. Benchmark scaling (production, Locust headless, 100 users, 2 phút)

| Số instance | RPS | p50 (ms) | p95 (ms) | p99 (ms) | Failures |
|---|---|---|---|---|---|
| 1 instance | 148.2 | 260.4 | 485.6 | 1720.5 | 0.2% |
| 3 instances | 392.5 | 165.2 | 245.8 | 1610.2 | 0.0% |

**Giải thích kết quả:**
- Khi mở rộng từ 1 lên 3 instances sau Nginx Load Balancer, thông lượng xử lý (RPS) tăng vọt gần 2.65 lần (từ 148 lên 392 RPS), độ trễ p50 và p95 giảm đáng kể nhờ tải được chia đều theo cơ chế round-robin và state được đồng bộ tập trung trên Redis.
- Tuy nhiên p99 chỉ giảm nhẹ (từ 1720ms xuống 1610ms) vì hiện tượng tail latency bắt nguồn từ việc mô phỏng nghẽn mạng ở upstream LLM (`MOCK_SLOW_RATE`), không phụ thuộc hoàn toàn vào số lượng replica của ứng dụng.

---

## 6. Kết luận

- **3 điều học được về benchmark & observability:**
  1. Không bao giờ tin vào độ trễ trung bình (average latency); luôn thiết lập SLO và alert dựa trên các phân vị p95/p99 để kiểm soát tail latency.
  2. Kiến trúc Stateless kết hợp Redis là điều kiện tiên quyết để hệ thống có thể mở rộng ngang (horizontal scaling) mà không làm mất trạng thái phiên làm việc của người dùng.
  3. Kết hợp chặt chẽ 3 trụ cột Observability: Metrics báo *có sự cố*, Traces chỉ rõ *bước nào bị nghẽn*, và Logs giải thích chi tiết *nguyên nhân sự cố xảy ra*.
- **Nếu đưa agent này lên production thật, sẽ thêm:**
  - Semantic Caching (Redis) để cache các câu trả lời tương tự, giảm 30-40% chi phí gọi LLM.
  - Circuit Breaker pattern (với fallback model/message) khi upstream LLM bị timeout hoặc 503 liên tục.
  - Alert thông minh phát hiện độ trôi dạt dữ liệu (data drift) và hallucination rate thời gian thực.
