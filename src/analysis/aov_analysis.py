"""
aov_analysis.py

Mục đích:
- Tính toán chỉ số AOV theo nhiều chiều phân tích.

Việc cần làm:
- get_total_aov(conn).
- get_aov_by_region(conn).
- get_aov_by_reseller(conn).
- get_aov_by_salesperson(conn).
- Kiểm tra công thức dùng COUNT(DISTINCT SalesOrderNumber).

Lưu ý:
- File hiện chỉ có ghi chú, chưa có logic xử lý.
- Khi bắt đầu code, giữ tên hàm rõ ràng, có docstring ngắn, và không hard-code đường dẫn tùy tiện.
- Nếu thay đổi output của hàm, báo cho người phụ trách dashboard để tránh lỗi tích hợp.
"""
