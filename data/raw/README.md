# data/raw

Thư mục này lưu dữ liệu gốc của dự án.

## Quy tắc làm việc
- Không chỉnh sửa trực tiếp dữ liệu gốc.
- File chính của bài: `sales_analysis.db`.
- Nếu thay database mới, giữ nguyên tên file hoặc cập nhật lại đường dẫn trong `src/data/db_connection.py`.
- Khi phân tích, chỉ đọc dữ liệu từ đây rồi xuất kết quả sang `data/processed/`.

## Người phụ trách đề xuất
Leader hoặc thành viên phụ trách Database / KPI kiểm tra file ở đây trước khi cả nhóm bắt đầu code.
