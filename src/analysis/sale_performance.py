# Import pandas để đọc kết quả SQL thành DataFrame.
import pandas as pd


#nơi viết hàm xử lý 


def main():
    

    # Import hàm kết nối database.
    # Import đặt trong main để tránh lỗi vòng lặp import khi cần.
    from src.data.db_connection import get_connection

    # Tạo kết nối tới database.
    conn = get_connection()

    

    # Đóng kết nối database sau khi test xong.
    conn.close()


# Chỉ chạy main() khi file này được chạy trực tiếp.
# Nếu file này được import ở notebook hoặc file khác, main() sẽ không tự chạy.
if __name__ == "__main__":
    main()