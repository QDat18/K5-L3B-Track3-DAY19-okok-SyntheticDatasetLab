# Team

LAB 19 · Dataset từ environment của bạn. Nhóm 1–3 người · 105 phút trong buổi · nộp 12:45–13:00.

Hai phần: **environment** (task + verifier) và **dataset** (sinh → chấm → lọc). Nộp ba thứ: code, dataset, README một trang. Cách chấm: [RUBRIC.md](RUBRIC.md).

## Thông tin nhóm

- Tên nhóm (`TenNhom`, không dấu, không khoảng trắng): `okok` 
- Lớp: `L3B`
- Nơi nộp (repo, notebook hoặc thư mục; hình thức tự do, miễn người khác mở ra và hiểu được):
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
- Xây dựng verifier chạy SQLite read-only trên nhiều seed DB (kể cả seed ẩn), kiểm tra số cột, tập kết quả, thứ tự (nếu yêu cầu) và trả `PASS`/`FAIL` kèm lý do (`syntax_error`, `wrong_columns`, `wrong_rows`, `unsafe_query`).
- Thực hiện 4 ca thử lừa verifier (hardcode output `seed=42`, `SELECT *` dư cột, thiếu `DISTINCT`, `DROP TABLE`/multi-statement, bỏ `ORDER BY`) trong `tests/test_verifier.py` — tất cả đều bị verifier chặn đúng lý do.
- Có sử dụng AI coding assistant hỗ trợ tạo khung code và test case cho Phần 1.

### Bằng chứng

- Đường dẫn file: `env/db_builder.py`, `env/tasks.py` (10 tasks), `env/sql_env.py`, `tests/test_verifier.py` (7 test cases).
- Lệnh chạy kiểm thử verifier & ca thử lừa: `python -m unittest discover -s tests -v` (kết quả: `Ran 7 tests in 0.042s — OK`).

## DoAnhThu-2A202603815

### Phần việc phụ trách

Phần 2 (Sinh, chấm, lọc Dataset & viết README nộp bài). Phụ trách thư mục/file: `pipeline/` (script sinh dữ liệu từ model, chấm qua verifier, lọc & thống kê), `data/` (mẫu giữ lại + mẫu bị loại kèm lý do), và báo cáo README một trang. Không sửa logic trong `env/` để tránh conflict.

### Đóng góp cụ thể

- Viết script gọi model chạy nhiều lượt trên interface của Phần 1, lưu toàn bộ log/trajectory và kết quả chấm từ verifier.
- Lọc dataset: xuất tập mẫu `PASS` được giữ lại và trích một số mẫu `FAIL` bị loại kèm lý do từ verifier.
- Viết script/lệnh đếm số liệu trung thực (tổng số lượt sinh, số giữ, số loại) đảm bảo người khác chạy lại cho đúng cùng con số.
- Tổng hợp README một trang: mô tả task, tóm tắt điều kiện verifier, bảng số liệu, tóm tắt ca thử lừa từ Phần 1, và nêu rõ giới hạn/phần còn thiếu của dữ liệu.
- *(Nếu dùng AI coding assistant, ghi một dòng xác nhận tại đây và trong README).*

### Bằng chứng

- Đường dẫn file / mã commit: *(điền sau khi hoàn thành Phần 2)*
- Lệnh chạy sinh/lọc & tính lại số liệu: *(điền lệnh chạy để người khác tự đếm lại được số sinh, số giữ, số loại)*
- Phần chưa chạy (nếu có): *(ghi trung thực tình trạng tại đây và trong README)*
