"""
db_connection.py

Mục đích:
- Quản lý kết nối đến database SQLite `data/raw/sales_analysis.db`.

Việc cần làm:
- Viết hàm tạo connection.
- Kiểm tra database có tồn tại hay không.
- Đảm bảo các module khác dùng chung một cách kết nối thống nhất.

Lưu ý:
- File hiện chỉ có ghi chú, chưa có logic xử lý.
- Khi bắt đầu code, giữ tên hàm rõ ràng, có docstring ngắn, và không hard-code đường dẫn tùy tiện.
- Nếu thay đổi output của hàm, báo cho người phụ trách dashboard để tránh lỗi tích hợp.
"""
