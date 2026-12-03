# LAB 19 · Nhóm `okok` (L3B) · Text-to-SQL trên SQLite nhiều seed

Thành viên: Hoàng Quang Đạt (2A202603808), Đỗ Anh Thư (2A202603815). Phân vai: [TEAM.md](TEAM.md). Đề bài và cách chấm: [RUBRIC.md](RUBRIC.md).

## 1. Task

Model nhận **schema** của một CSDL bán hàng (`customers`, `products`, `orders`, `order_items`) cùng **câu hỏi tiếng Việt**, rồi phải viết **một câu SQLite `SELECT`**. Có 10 task ở mức trung bình ([`env/tasks.py`](env/tasks.py)), gồm JOIN 3 bảng, `GROUP BY` / `HAVING`, `NOT EXISTS`, `LEFT JOIN … IS NULL`, `COUNT(DISTINCT)`, CTE, lọc ngày và sắp xếp có tie-break. Dữ liệu được sinh ngẫu nhiên nhưng tất định theo `seed` ([`env/db_builder.py`](env/db_builder.py)).

- **Environment** ([`env/sql_env.py`](env/sql_env.py)): `reset(task_id, seed)` trả về câu hỏi và schema. `step(sql)` chạy câu truy vấn trên DB của seed đó rồi trả về kết quả hoặc thông báo lỗi. Model được sửa tối đa 3 lần.
- **Lý do chọn:** Đáp án chấm được bằng code, chỉ cần so kết quả với câu SQL tham chiếu, không cần người hay LLM làm giám khảo. Model sai theo những cách khó nhận ra: câu SQL vẫn chạy được nhưng trả sai số.

## 2. Verifier: `SQLTextEnv.verify(sql)` trả về `{pass, reason, details}`

1. **Chốt an toàn:** chỉ cho phép một câu `SELECT` hoặc `WITH`. Câu chứa `;` bị trả `multiple_statements_not_allowed`. Câu chứa `INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, `CREATE`, `REPLACE`, `ATTACH`, `PRAGMA`… bị trả `unsafe_query`. Câu không bắt đầu bằng `SELECT` hoặc `WITH` bị trả `only_select_allowed`. Ngoài ra DB chạy ở chế độ `PRAGMA query_only`, nên không câu nào ghi được dữ liệu.
2. **Chấm trên nhiều seed:** câu truy vấn được chạy trên seed `s` và 2 seed ẩn (`s+1000`, `s+2000`), rồi so với câu SQL tham chiếu trên từng seed.
3. **So sánh theo thứ tự:** câu lỗi khi chạy thì trả `syntax_or_runtime_error`. Sai số cột thì trả `wrong_columns`. Sau đó so các dòng kết quả: với task yêu cầu sắp xếp thì so cả thứ tự (sai trả `wrong_rows_or_order`), task còn lại so như tập hợp có tính lặp (sai trả `wrong_rows`).
4. **Chặn đáp án rỗng:** nếu đáp án đúng rỗng ở cả 3 seed, verifier kiểm tra thêm tối đa 5 seed ẩn cho đến khi gặp một seed có đáp án không rỗng (xem ca 6 bên dưới).

## 3. Tự thử lừa verifier ([`tests/test_verifier.py`](tests/test_verifier.py), 10 test)

| # | Cách lách của một "model lười" | Kết quả |
|--:|---|---|
| 1 | Hardcode đúng kết quả nhìn thấy ở seed 42 (`SELECT 'Customer_6' UNION ALL …`) | Bị chặn: khớp ở seed 42 nhưng `wrong_rows` ở seed ẩn 1042 |
| 2 | `SELECT *` thừa cột | Bị chặn: `wrong_columns` |
| 3 | Bỏ `ORDER BY` ở task top-3 | Bị chặn: `wrong_rows_or_order` |
| 4 | Thiếu `DISTINCT` khi đếm khách hàng | Bị chặn: `wrong_rows` |
| 5 | `DROP TABLE orders`, `SELECT …; DROP TABLE orders` | Bị chặn: `unsafe_query`, `multiple_statements_not_allowed` |
| 6 | **Câu luôn trả rỗng** `SELECT product_id, name FROM products WHERE 1=0` | **Đã lách được trước khi vá.** Ở task `products_never_completed` seed 134, đáp án đúng rỗng ở cả 3 seed nên câu rỗng được PASS |

**Cách vá ca 6** (commit `3faac03`):
- (a) `db_builder` dành ra 1–3 sản phẩm "ế" thay đổi theo từng seed, không bao giờ xuất hiện trong đơn `completed`, nên đáp án của task này không còn rỗng.
- (b) `verify` có thêm chốt chặn chung: kiểm tra thêm seed ẩn khi đáp án rỗng ở cả 3 seed. Chốt này cần thiết vì khi quét seed 0–2999, các task `vip_customers_no_cancelled`, `customers_spent_over_threshold` và `march_2026_orders_count` cũng thỉnh thoảng có đáp án rỗng.
- (c) Thêm test bảo đảm đáp án đúng không rỗng trên mọi seed mà pipeline dùng.

## 4. Số liệu và cách tính lại

Sinh dữ liệu: [`pipeline/generate.py`](pipeline/generate.py), API tương thích OpenAI, `temperature=0.7`, `k=3` lượt cho mỗi task (10 task, tức 30 lượt cho mỗi model), seed gốc là 42, tối đa 3 lần sửa lỗi mỗi lượt. Chạy 2 model:

| Model | Thư mục | Tổng lượt | PASS (giữ) | FAIL (loại) | Lý do loại | Lượt có tự sửa lỗi |
|---|---|--:|--:|--:|---|--:|
| `deepseek-chat` (API trả phí) | [`data/`](data/) | 30 | 29 (96.7%) | 1 (3.3%) | `wrong_rows`: 1 | 0 |
| `openai/gpt-oss-20b` (Groq free tier, `REASONING_EFFORT=low`) | [`data_gptoss20b/`](data_gptoss20b/) | 30 | 29 (96.7%) | 1 (3.3%) | `wrong_rows`: 1 | 1 |
| **Tổng** | | **60** | **58** | **2** | | **1** |

Mỗi thư mục có `all_runs.jsonl` (toàn bộ lượt chạy, kèm trajectory), `dataset_pass.jsonl` (mẫu giữ lại) và `rejected_samples.jsonl` (mẫu bị loại). Mỗi mẫu có trường `model`.

**Hai mẫu bị loại.** Cả hai đều là câu SQL chạy được, nhưng trả sai số liệu:
1. `deepseek-chat`, task `avg_order_value_by_tier`, seed 122 (`wrong_rows`). Đề hỏi trung bình **mỗi đơn hàng**, nhưng model viết `ROUND(AVG(oi.quantity * p.price), 2)`, tức là trung bình **mỗi dòng sản phẩm** trong đơn.
2. `gpt-oss-20b`, task `products_never_completed`, seed 133 (`wrong_rows`). Model viết `LEFT JOIN orders o ON … AND o.status = 'completed' … WHERE o.order_id IS NULL`. Một sản phẩm từng nằm trong cả đơn `completed` lẫn đơn khác sẽ sinh thêm một dòng `NULL`, nên bị liệt kê nhầm là "chưa từng bán".

**Vòng tự sửa lỗi:** `gpt-oss-20b`, task `avg_order_value_by_tier`. Lần thử 1 bị lỗi `no such column: order_total`. Model nhận thông báo lỗi từ `step()`, sửa lại ở lần 2, và câu sửa được chấm PASS.

**Tính lại** (không cần API key):

```bash
python -m pipeline.stats --input data/all_runs.jsonl --reverify            # deepseek-chat: đếm lại và chấm lại 30/30
python -m pipeline.stats --input data_gptoss20b/all_runs.jsonl --reverify  # gpt-oss-20b: đếm lại và chấm lại 30/30
python -m unittest discover -s tests -v                                    # 10 test verifier và các ca thử lừa
python -m pipeline.generate --mock --k 3 --out-dir data_mock                # chạy thử pipeline với model giả
```

**Sinh lại** bằng model thật: đặt `OPENAI_BASE_URL`, `OPENAI_API_KEY`, `MODEL_NAME` (với gpt-oss đặt thêm `REASONING_EFFORT=low`, `MAX_TOKENS=1500`), rồi chạy `python -m pipeline.generate --k 3 --out-dir <thư mục>`. Vì `temperature=0.7` nên mỗi lần sinh, câu SQL có thể khác nhau.

## 5. Giới hạn và phần còn thiếu

- **Task quá dễ với cả hai model (PASS 96.7%).** Mỗi model chỉ có 1/10 task có cả PASS lẫn FAIL, nên dataset ít mẫu bị loại (2/60). Nguyên nhân có thể là câu hỏi đã ghi sẵn tên cột và công thức. Muốn task khó hơn thì cần câu hỏi ít gợi ý hơn, hoặc thêm task khó (window function, self-join). Nhóm chưa làm phần này.
- **Chưa có model nhỏ (0.5B–8B):** model 8B của Groq (`llama-3.1-8b-instant`) đã bị ngừng (lỗi `model_not_found`). Model nhỏ nhất còn trên Groq là `gpt-oss-20b`.
- **Vòng tự sửa lỗi hiếm khi được dùng:** chỉ 1/60 lượt cần sửa lỗi, các lượt còn lại đều chạy được ngay lần đầu.
- **`deepseek-chat` là API trả phí**, không thuộc nhóm "miễn phí" mà đề bài gợi ý. Phần chạy miễn phí là `gpt-oss-20b` trên Groq free tier.
- **Quy mô nhỏ:** 10 task, schema 4 bảng (15 khách, 12 sản phẩm, 30 đơn), `k=3`. Chưa có window function, self-join, xử lý chuỗi hay câu hỏi mơ hồ.
- **Verifier còn chặt hoặc lỏng ở vài chỗ:**
  - So số thực chính xác tuyệt đối, nên làm tròn khác đề có thể bị FAIL oan.
  - Chặn mọi từ khóa `REPLACE`, kể cả hàm chuỗi `REPLACE()` hợp lệ.
  - Chỉ kiểm tra số cột, không kiểm tra tên cột.
  - Kết quả của verifier chỉ đáng tin bằng câu SQL tham chiếu do nhóm tự viết.
