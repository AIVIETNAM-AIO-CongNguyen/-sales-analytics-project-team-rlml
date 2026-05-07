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
from pathlib import Path
import sqlite3


def get_database_path():
    """
    Trả về đường dẫn tuyệt đối tới file database.

    Database nằm tại:
    data/raw/sales_analysis.db
    """
    project_root = Path(__file__).resolve().parents[2]
    database_path = project_root / "data" / "raw" / "sales_analysis.db"

    return database_path


def get_connection():
    """
    Tạo kết nối tới SQLite database.

    Output:
        sqlite3.Connection
    """
    database_path = get_database_path()

    if not database_path.exists():
        raise FileNotFoundError(f"Không tìm thấy database tại: {database_path}")

    conn = sqlite3.connect(database_path)
    return conn


def main():
    """
    Hàm test nhanh file db_connection.py.
    Chạy bằng lệnh:

        python -m src.data.db_connection
    """
    conn = get_connection()
    print("Kết nối database thành công!")

    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")

    tables = cursor.fetchall()
    print("Danh sách bảng trong database:")
    for table in tables:
        print("-", table[0])

    conn.close()


if __name__ == "__main__":
    main()