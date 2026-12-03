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

- Đường dẫn file: `env/db_builder.py`, `env/tasks.py` (10 tasks), `env/sql_env.py`, `tests/test_verifier.py` (10 test; 7 test ban đầu của Đạt và 3 test Thư thêm khi vá lỗ hổng).
- Lệnh chạy kiểm thử verifier & ca thử lừa: `python -m unittest discover -s tests -v` (kết quả: `Ran 10 tests in 0.131s`, `OK`).

## DoAnhThu-2A202603815

### Phần việc phụ trách

Phần 2 (Sinh, chấm, lọc Dataset & viết README nộp bài). Phụ trách thư mục/file: `pipeline/` (script sinh dữ liệu từ model, chấm qua verifier, lọc & thống kê), `data/` (mẫu giữ lại + mẫu bị loại kèm lý do), và báo cáo README một trang. Ngoài phần này, có sửa thêm `env/db_builder.py`, `env/sql_env.py` và `tests/test_verifier.py` để vá lỗ hổng verifier (xem bên dưới).

### Đóng góp cụ thể

- Kết nối pipeline với 2 model thật qua API tương thích OpenAI: `deepseek-chat` (thư mục `data/`) và `openai/gpt-oss-20b` trên Groq free tier (thư mục `data_gptoss20b/`). Sinh `k=3` lượt cho mỗi task, tức 60 lượt tổng cộng; chấm từng lượt bằng verifier và lọc vào `dataset_pass.jsonl` / `rejected_samples.jsonl`.
- Sửa pipeline để chạy được với Groq: tự chờ rồi gọi lại khi bị lỗi 429; đặt User-Agent riêng vì Cloudflare chặn User-Agent mặc định của Python (403, mã 1010); thêm `MAX_TOKENS` và `REASONING_EFFORT` cho model có bước suy nghĩ.
- Ghi tên model vào từng mẫu (`pipeline/generate.py`). Thêm `--reverify` vào `pipeline/stats.py` để người khác chấm lại toàn bộ dataset bằng verifier và đếm lại số liệu mà không cần API key.
- Tự thử lừa verifier và tìm ra lỗ hổng "câu truy vấn luôn trả rỗng" (`... WHERE 1=0` được PASS ở task `products_never_completed`, seed 134). Đã vá trong `env/db_builder.py` + `env/sql_env.py`, thêm 3 test (7 → 10 test). (sửa vào phần `env/` của Đạt để vá lỗ hổng).
- Phân tích 2 mẫu bị loại (`avg_order_value_by_tier`: tính trung bình theo dòng sản phẩm thay vì theo đơn hàng; `products_never_completed`: lỗi `LEFT JOIN … IS NULL` sinh dòng `NULL` thừa) và 1 lượt tự sửa lỗi thành công, rồi viết README nộp bài: task, verifier, các ca thử lừa, số liệu, giới hạn.
- Có dùng AI coding assistant để hỗ trợ viết code, test và báo cáo.

### Bằng chứng

- Đường dẫn file / mã commit: `pipeline/generate.py`, `pipeline/stats.py`, `data/` (deepseek-chat), `data_gptoss20b/` (gpt-oss-20b), `README.md`. Commit `3faac03` (vá verifier) và `440e33b` (dataset DeepSeek).
- Lệnh chạy sinh/lọc & tính lại số liệu:
  - Sinh: `python -m pipeline.generate --k 3` với `MODEL_NAME=deepseek-chat`, và `python -m pipeline.generate --k 3 --out-dir data_gptoss20b` với `MODEL_NAME=openai/gpt-oss-20b`, `REASONING_EFFORT=low`, `MAX_TOKENS=1500`. Mỗi model cho `Generated: 30 | PASS (kept): 29 | FAIL (rejected): 1`.
  - Tính lại: `python -m pipeline.stats --input data/all_runs.jsonl --reverify` và `python -m pipeline.stats --input data_gptoss20b/all_runs.jsonl --reverify`. Mỗi lệnh cho 30 lượt, 29 PASS (96.7%), 1 FAIL (`wrong_rows`), `Re-verified: 30/30`.
- Phần chưa chạy (nếu có): chưa có model 0.5B–8B (`llama-3.1-8b-instant` của Groq đã bị ngừng), nên cả hai model đều PASS 96.7%. Vòng tự sửa lỗi chỉ được kích hoạt 1/60 lượt. `deepseek-chat` là API trả phí. Tất cả đã ghi trong mục Giới hạn của README.
