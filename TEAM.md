# Team

LAB 19 · Dataset từ environment của bạn. Nhóm 1–3 người · 105 phút trong buổi · nộp 12:45–13:00.

Hai phần: **environment** (task + verifier) và **dataset** (sinh → chấm → lọc). Nộp ba thứ: code, dataset, README một trang. Cách chấm: [RUBRIC.md](RUBRIC.md).

## Thông tin nhóm

- Tên nhóm (`TenNhom`, không dấu, không khoảng trắng): `okok` 
- Lớp: `L3B`
- Nơi nộp (repo, notebook hoặc thư mục; hình thức tự do, miễn người khác mở ra và hiểu được): repo https://github.com/QDat18/K5-L3B-Track3-DAY19-okok-SyntheticDatasetLab, báo cáo một trang ở [README.md](README.md)
- Task nhóm chọn: Text-to-SQL trên SQLite nhiều seed (có vòng lặp tự sửa lỗi)

## Thành viên

Họ tên đầy đủ và MSSV của mọi thành viên. Nhóm một người chỉ điền dòng 1; nhóm hai người để trống dòng 3.

Vai do nhóm tự chia theo hai phần của lab:

- **Environment:** task, `reset` / action / `step`, chỗ model làm việc.
- **Verifier:** code trả PASS hoặc FAIL kèm lý do, và một ca đã thử lừa verifier (kết quả, và cách vá nếu lách được).
- **Dataset và README:** số lượt sinh, số giữ, vài mẫu bị loại kèm lý do, giới hạn còn thiếu.

| STT | Họ và tên | MSSV | Vai |
| --: | --------- | ---- | --- |
|   1 | Hoàng Quang Đạt | 2A202603808 | Phần 1: Environment, Verifier & Red-team |
|   2 | Đỗ Anh Thư | 2A202603815 | Phần 2: Dataset Pipeline, Thống kê & README |
|   3 |           |      |     |

## Cá nhân

Mỗi thành viên tự viết một mục bên dưới (chép mẫu, đổi tiêu đề thành họ tên không dấu và MSSV, ví dụ `## NguyenVanAn-20241234`).

## HoangQuangDat-2A202603808

### Phần việc phụ trách

Phần 1 (Environment, Verifier & thử lừa verifier). Phụ trách thư mục/file: `env/` (environment, task generator, reference solver, verifier) và `tests/test_verifier.py`. Không sửa `pipeline/`, `data/` để tránh conflict.

### Đóng góp cụ thể

- Thiết kế bộ câu hỏi SQL đa bảng (`customers`, `orders`, `products`, `order_items`) có độ khó trung bình (JOIN, GROUP BY, HAVING, NULL, lọc ngày) và chuẩn hóa interface cố định (`reset(seed)`, `step(sql)`, `verify() -> {pass, reason}`) để Phần 2 gọi độc lập.
- Viết reference SQL chuẩn cho từng task để kiểm tra dữ liệu sinh theo seed chắc chắn giải được.
- Xây dựng verifier chạy SQLite read-only trên nhiều seed DB (kể cả seed ẩn), kiểm tra số cột, tập kết quả, thứ tự (nếu yêu cầu) và trả `PASS`/`FAIL` kèm lý do (`unsafe_query`, `multiple_statements_not_allowed`, `only_select_allowed`, `syntax_or_runtime_error`, `wrong_columns`, `wrong_rows`, `wrong_rows_or_order`).
- Thực hiện 5 ca thử lừa verifier (hardcode output `seed=42`, `SELECT *` dư cột, thiếu `DISTINCT`, `DROP TABLE`/multi-statement, bỏ `ORDER BY`) trong `tests/test_verifier.py`, tất cả đều bị verifier chặn đúng lý do. Ca thứ 6 (câu truy vấn luôn trả rỗng lách được verifier) do Thư tìm ra và vá; ca hardcode được Thư viết lại để thật sự kiểm tra trên seed ẩn (xem mục của Thư).
- Có sử dụng AI coding assistant hỗ trợ tạo khung code và test case cho Phần 1.

### Bằng chứng

- Đường dẫn file: `env/db_builder.py`, `env/tasks.py` (10 task gốc của Đạt; 5 task khó do Thư thêm sau), `env/sql_env.py`, `tests/test_verifier.py` (11 test; 7 test ban đầu của Đạt, 4 test Thư thêm).
- Lệnh chạy kiểm thử verifier & ca thử lừa: `python -m unittest discover -s tests -v` (kết quả: `Ran 11 tests`, `OK`).

## DoAnhThu-2A202603815

### Phần việc phụ trách

Phần 2 (Sinh, chấm, lọc Dataset & viết README nộp bài). Phụ trách thư mục/file: `pipeline/` (script sinh dữ liệu từ model, chấm qua verifier, lọc & thống kê), `data/` (mẫu giữ lại + mẫu bị loại kèm lý do), và báo cáo README một trang. Ngoài phần này, có sửa thêm `env/db_builder.py`, `env/sql_env.py`, `env/tasks.py` và `tests/test_verifier.py` để vá lỗ hổng verifier và thêm task khó (xem bên dưới).

### Đóng góp cụ thể

- Kết nối pipeline với 2 model thật qua API tương thích OpenAI: `deepseek-chat` (thư mục `data/`) và `openai/gpt-oss-20b` trên Groq free tier (thư mục `data_gptoss20b/`, `data_v2_gptoss20b/`). Sinh `k=3` lượt cho mỗi task, tổng cộng 105 lượt; chấm từng lượt bằng verifier và lọc vào `dataset_pass.jsonl` / `rejected_samples.jsonl`.
- Thấy v1 quá dễ (PASS 96.7%) nên thêm 5 task khó vào `env/tasks.py`. Mỗi task có một bẫy (chia số nguyên, hòa điểm, cộng dồn, "mọi đơn", gộp nhóm hai tầng). Thêm test kiểm tra câu SQL mắc bẫy phải FAIL (10 → 11 test). Chạy lại v2 được PASS 86.7% (39/45), 6 FAIL.
- Sửa pipeline để chạy được với Groq: tự chờ rồi gọi lại khi bị lỗi 429; đặt User-Agent riêng vì Cloudflare chặn User-Agent mặc định của Python (403, mã 1010); thêm `MAX_TOKENS` và `REASONING_EFFORT` cho model có bước suy nghĩ.
- Ghi tên model vào từng mẫu (`pipeline/generate.py`). Thêm `--reverify` vào `pipeline/stats.py` để người khác chấm lại toàn bộ dataset bằng verifier và đếm lại số liệu mà không cần API key.
- Tự thử lừa verifier và tìm ra lỗ hổng "câu truy vấn luôn trả rỗng" (`... WHERE 1=0` được PASS ở task `products_never_completed`, seed 134). Đã vá trong `env/db_builder.py` + `env/sql_env.py`, thêm 3 test (7 → 10 test). (sửa vào phần `env/` của Đạt để vá lỗ hổng).
- Phân tích 8 mẫu bị loại (quên điều kiện "đã đặt hàng" với `NOT EXISTS`; `HAVING` đặt sai mức gộp nhóm; `LEFT JOIN … IS NULL` sinh dòng `NULL` thừa; tính trung bình theo dòng thay vì theo đơn) và 2 lượt tự sửa lỗi thành công, rồi viết README nộp bài: task, verifier, các ca thử lừa, số liệu, giới hạn.
- Có dùng AI coding assistant để hỗ trợ viết code, test và báo cáo.

### Bằng chứng

- Đường dẫn file / mã commit: `pipeline/generate.py`, `pipeline/stats.py`, `env/tasks.py` (5 task khó), `data/` (v1 deepseek-chat), `data_gptoss20b/` (v1 gpt-oss-20b), `data_v2_gptoss20b/` (v2 gpt-oss-20b), `README.md`. Commit `3faac03` (vá verifier) và `440e33b` (dataset DeepSeek).
- Lệnh chạy sinh/lọc & tính lại số liệu:
  - Sinh: `python -m pipeline.generate --k 3` với `MODEL_NAME=deepseek-chat`, và `python -m pipeline.generate --k 3 --out-dir data_gptoss20b` với `MODEL_NAME=openai/gpt-oss-20b`, `REASONING_EFFORT=low`, `MAX_TOKENS=1500`. Mỗi model ở v1 cho `Generated: 30 | PASS (kept): 29 | FAIL (rejected): 1`. v2: `python -m pipeline.generate --k 3 --out-dir data_v2_gptoss20b` cho `Generated: 45 | PASS (kept): 39 | FAIL (rejected): 6`.
  - Tính lại: `python -m pipeline.stats --input data/all_runs.jsonl --reverify` và `python -m pipeline.stats --input data_gptoss20b/all_runs.jsonl --reverify`. Mỗi lệnh cho 30 lượt, 29 PASS (96.7%), 1 FAIL (`wrong_rows`), `Re-verified: 30/30`. `python -m pipeline.stats --input data_v2_gptoss20b/all_runs.jsonl --reverify` cho 45 lượt, 39 PASS (86.7%), 6 FAIL (`wrong_rows`), `Re-verified: 45/45`.
- Phần chưa chạy (nếu có): chưa có model 0.5B–8B (`llama-3.1-8b-instant` của Groq đã bị ngừng), nên tỉ lệ PASS cao (96.7% ở v1, 86.7% ở v2). Vòng tự sửa lỗi chỉ được kích hoạt 2/105 lượt. `deepseek-chat` là API trả phí và không chạy lại ở v2. Tất cả đã ghi trong mục Giới hạn của README.
