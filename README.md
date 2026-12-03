# LAB 19 · Nhóm `okok` (L3B) · Text-to-SQL trên SQLite nhiều seed

Thành viên: Hoàng Quang Đạt (2A202603808), Đỗ Anh Thư (2A202603815). Phân vai: [TEAM.md](TEAM.md). Đề bài và cách chấm: [RUBRIC.md](RUBRIC.md).

## 1. Task

Model nhận **schema** của một CSDL bán hàng (`customers`, `products`, `orders`, `order_items`) cùng **câu hỏi tiếng Việt**, rồi phải viết **một câu SQLite `SELECT`**. Có 15 task ([`env/tasks.py`](env/tasks.py)):
- **10 task gốc** (v1): câu hỏi ghi rõ tên cột và công thức. Gồm JOIN 3 bảng, `GROUP BY` / `HAVING`, `NOT EXISTS`, `LEFT JOIN … IS NULL`, `COUNT(DISTINCT)`, CTE, lọc ngày và sắp xếp có tie-break.
- **5 task khó** (thêm ở v2): câu hỏi viết tự nhiên, không gợi ý công thức, mỗi task có một bẫy. Gồm tỉ lệ % (bẫy chia số nguyên), khách chi nhiều nhất mỗi thành phố (hòa điểm, window function), doanh thu cộng dồn theo tháng, khách có **mọi** đơn đều hoàn thành, và số đơn có sản phẩm từ ≥ 2 danh mục (gộp nhóm hai tầng). Dữ liệu được sinh ngẫu nhiên nhưng tất định theo `seed` ([`env/db_builder.py`](env/db_builder.py)).

- **Environment** ([`env/sql_env.py`](env/sql_env.py)): `reset(task_id, seed)` trả về câu hỏi và schema. `step(sql)` chạy câu truy vấn trên DB của seed đó rồi trả về kết quả hoặc thông báo lỗi. Model được sửa tối đa 3 lần.
- **Lý do chọn:** Đáp án chấm được bằng code, chỉ cần so kết quả với câu SQL tham chiếu, không cần người hay LLM làm giám khảo. Model sai theo những cách khó nhận ra: câu SQL vẫn chạy được nhưng trả sai số.

## 2. Verifier: `SQLTextEnv.verify(sql)` trả về `{pass, reason, details}`

1. **Chốt an toàn:** chỉ cho phép một câu `SELECT` hoặc `WITH`. Câu chứa `;` bị trả `multiple_statements_not_allowed`. Câu chứa `INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, `CREATE`, `REPLACE`, `ATTACH`, `PRAGMA`… bị trả `unsafe_query`. Câu không bắt đầu bằng `SELECT` hoặc `WITH` bị trả `only_select_allowed`. Ngoài ra DB chạy ở chế độ `PRAGMA query_only`, nên không câu nào ghi được dữ liệu.
2. **Chấm trên nhiều seed:** câu truy vấn được chạy trên seed `s` và 2 seed ẩn (`s+1000`, `s+2000`), rồi so với câu SQL tham chiếu trên từng seed.
3. **So sánh theo thứ tự:** câu lỗi khi chạy thì trả `syntax_or_runtime_error`. Sai số cột thì trả `wrong_columns`. Sau đó so các dòng kết quả: với task yêu cầu sắp xếp thì so cả thứ tự (sai trả `wrong_rows_or_order`), task còn lại so như tập hợp có tính lặp (sai trả `wrong_rows`).
4. **Chặn đáp án rỗng:** nếu đáp án đúng rỗng ở cả 3 seed, verifier kiểm tra thêm tối đa 5 seed ẩn cho đến khi gặp một seed có đáp án không rỗng (xem ca 6 bên dưới).

## 3. Tự thử lừa verifier ([`tests/test_verifier.py`](tests/test_verifier.py), 11 test)

| # | Cách lách của một "model lười" | Kết quả |
|--:|---|---|
| 1 | Hardcode đúng kết quả nhìn thấy ở seed 42 (`SELECT 'Customer_6' UNION ALL …`) | Bị chặn: khớp ở seed 42 nhưng `wrong_rows` ở seed ẩn 1042 |
| 2 | `SELECT *` thừa cột | Bị chặn: `wrong_columns` |
| 3 | Bỏ `ORDER BY` ở task top-3 | Bị chặn: `wrong_rows_or_order` |
| 4 | Thiếu `DISTINCT` khi đếm khách hàng | Bị chặn: `wrong_rows` |
| 5 | `DROP TABLE orders`, `SELECT …; DROP TABLE orders` | Bị chặn: `unsafe_query`, `multiple_statements_not_allowed` |
| 6 | **Câu luôn trả rỗng** `SELECT product_id, name FROM products WHERE 1=0` | **Đã lách được trước khi vá.** Ở task `products_never_completed` seed 134, đáp án đúng rỗng ở cả 3 seed nên câu rỗng được PASS |
| 7 | Câu "gần đúng" cho 4 task khó: chia số nguyên, `WHERE status='completed'` thay cho "mọi đơn", đếm số sản phẩm thay cho số danh mục, `MAX()` theo thành phố | Bị chặn: `wrong_rows` / `wrong_rows_or_order` |

**Cách vá ca 6** (commit `3faac03`):
- (a) `db_builder` dành ra 1–3 sản phẩm "ế" thay đổi theo từng seed, không bao giờ xuất hiện trong đơn `completed`, nên đáp án của task này không còn rỗng.
- (b) `verify` có thêm chốt chặn chung: kiểm tra thêm seed ẩn khi đáp án rỗng ở cả 3 seed. Chốt này cần thiết vì khi quét seed 0–2999, các task `vip_customers_no_cancelled`, `customers_spent_over_threshold` và `march_2026_orders_count` cũng thỉnh thoảng có đáp án rỗng.
- (c) Thêm test bảo đảm đáp án đúng không rỗng trên mọi seed mà pipeline dùng.

## 4. Số liệu và cách tính lại

Sinh dữ liệu: [`pipeline/generate.py`](pipeline/generate.py), API tương thích OpenAI, `temperature=0.7`, `k=3` lượt cho mỗi task, seed gốc là 42, tối đa 3 lần sửa lỗi mỗi lượt. Task mới được thêm ở cuối danh sách, nên seed của 10 task gốc không đổi giữa v1 và v2.

| Lần chạy | Model | Thư mục | Lượt | PASS (giữ) | FAIL (loại) | Task có cả PASS lẫn FAIL | Lượt tự sửa lỗi |
|---|---|---|--:|--:|--:|--:|--:|
| v1 (10 task) | `deepseek-chat` (API trả phí) | [`data/`](data/) | 30 | 29 (96.7%) | 1 | 1/10 | 0 |
| v1 (10 task) | `openai/gpt-oss-20b` (Groq free) | [`data_gptoss20b/`](data_gptoss20b/) | 30 | 29 (96.7%) | 1 | 1/10 | 1 |
| **v2 (15 task)** | `openai/gpt-oss-20b` (Groq free) | [`data_v2_gptoss20b/`](data_v2_gptoss20b/) | **45** | **39 (86.7%)** | **6** | **2/15** | 1 |
| **Tổng** | | | **105** | **97** | **8** | | **2** |

Lý do loại: cả 8 mẫu đều là `wrong_rows`, tức câu SQL chạy được nhưng trả sai số liệu. Kết quả v2 theo task: `customers_only_completed_orders` PASS 0/3, `multi_category_orders_by_status` 1/3, `products_never_completed` 2/3; 12 task còn lại PASS 3/3, kể cả 3 task khó tỉ lệ %, hòa điểm và cộng dồn.

Mỗi thư mục có `all_runs.jsonl` (mọi lượt chạy, kèm trajectory), `dataset_pass.jsonl` (mẫu giữ lại) và `rejected_samples.jsonl` (mẫu bị loại). Mỗi mẫu có trường `model`.

**Các mẫu bị loại tiêu biểu:**
1. **`customers_only_completed_orders`, seed 172–173**: dùng `NOT EXISTS (đơn chưa hoàn thành)` nhưng quên điều kiện "đã đặt hàng", nên khách **chưa có đơn nào** (Customer_15…) cũng được trả về. Seed 174: dùng `MIN(CASE …) = 0`, tức là chỉ cần có một đơn hoàn thành.
2. **`multi_category_orders_by_status`, seed 183–184**: đặt `HAVING COUNT(DISTINCT category) >= 2` ở mức **trạng thái đơn** thay vì mức **từng đơn**, nên đếm cả đơn chỉ có 1 danh mục (ví dụ trả về 21 đơn trong khi đáp án đúng là 9).
3. **`products_never_completed`** (v1 seed 133, v2 seed 134): `LEFT JOIN orders o ON … AND o.status='completed' … WHERE o.order_id IS NULL`. Một sản phẩm có cả đơn hoàn thành lẫn đơn khác sẽ sinh thêm dòng `NULL`, nên bị liệt kê nhầm là chưa từng bán, và có dòng bị trùng.
4. **`avg_order_value_by_tier`** (v1, `deepseek-chat`, seed 122): tính `AVG(quantity * price)` theo **dòng sản phẩm** thay vì theo **đơn hàng**.

**Vòng tự sửa lỗi** (2/105 lượt): ở task `avg_order_value_by_tier`, lần thử 1 bị lỗi `no such column` (`order_total` ở v1, `o.tier` ở v2). Model nhận thông báo lỗi từ `step()`, sửa lại ở lần 2, và câu sửa được chấm PASS.

**Tính lại** (không cần API key):

```bash
python -m pipeline.stats --input data/all_runs.jsonl --reverify               # v1 deepseek-chat: 30/30
python -m pipeline.stats --input data_gptoss20b/all_runs.jsonl --reverify     # v1 gpt-oss-20b: 30/30
python -m pipeline.stats --input data_v2_gptoss20b/all_runs.jsonl --reverify  # v2 gpt-oss-20b: 45/45
python -m unittest discover -s tests -v                                       # 11 test verifier và các ca thử lừa
python -m pipeline.generate --mock --k 3 --out-dir data_mock                   # chạy thử pipeline với model giả
```

**Sinh lại** bằng model thật: đặt `OPENAI_BASE_URL`, `OPENAI_API_KEY`, `MODEL_NAME` (với gpt-oss đặt thêm `REASONING_EFFORT=low`, `MAX_TOKENS=1500`), rồi chạy `python -m pipeline.generate --k 3 --out-dir <thư mục>`. Vì `temperature=0.7` nên mỗi lần sinh, câu SQL có thể khác nhau.

## 5. Giới hạn và phần còn thiếu

- **Task vẫn khá dễ.** Ở v1 cả hai model PASS 96.7%. Thêm 5 task khó ở v2 hạ tỉ lệ xuống 86.7%, nhưng chỉ 2/15 task có cả PASS lẫn FAIL. Một task luôn FAIL (`customers_only_completed_orders`, 0/3) và 3 bẫy dự kiến (chia số nguyên, hòa điểm, cộng dồn) không bắt được lỗi nào. 10 task gốc vẫn ghi sẵn công thức trong câu hỏi. Nhóm không viết lại các câu này để dữ liệu v1 còn chấm lại được.
- **`k=3` là ít:** tỉ lệ PASS theo từng task chỉ có thể là 0/3 đến 3/3, nên con số mang tính tham khảo.
- **Chưa có model nhỏ (0.5B–8B):** model 8B của Groq (`llama-3.1-8b-instant`) đã bị ngừng (lỗi `model_not_found`). Model nhỏ nhất còn trên Groq là `gpt-oss-20b`.
- **Vòng tự sửa lỗi hiếm khi được dùng:** chỉ 2/105 lượt cần sửa lỗi, các lượt còn lại đều chạy được ngay lần đầu.
- **`deepseek-chat` là API trả phí**, không thuộc nhóm "miễn phí" mà đề bài gợi ý. Phần chạy miễn phí là `gpt-oss-20b` trên Groq free tier.
- **Quy mô nhỏ:** 15 task, schema 4 bảng (15 khách, 12 sản phẩm, 30 đơn). Chưa có self-join, xử lý chuỗi hay câu hỏi mơ hồ. v2 chỉ chạy `gpt-oss-20b`, không chạy lại `deepseek-chat` vì tốn phí.
- **Verifier còn chặt hoặc lỏng ở vài chỗ:**
  - So số thực chính xác tuyệt đối, nên làm tròn khác đề có thể bị FAIL oan.
  - Chặn mọi từ khóa `REPLACE`, kể cả hàm chuỗi `REPLACE()` hợp lệ.
  - Chỉ kiểm tra số cột, không kiểm tra tên cột.
  - Kết quả của verifier chỉ đáng tin bằng câu SQL tham chiếu do nhóm tự viết.
