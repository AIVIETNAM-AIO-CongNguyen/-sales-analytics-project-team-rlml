"""
load_data.py

Mục đích:
- Chứa các hàm đọc bảng hoặc view từ database thành DataFrame.

Việc cần làm:
- Viết hàm đọc bảng Sales.
- Viết hàm đọc view `v_sales_detail`.
- Viết hàm đọc dữ liệu target nếu cần.

Lưu ý:
- File hiện chỉ có ghi chú, chưa có logic xử lý.
- Khi bắt đầu code, giữ tên hàm rõ ràng, có docstring ngắn, và không hard-code đường dẫn tùy tiện.
- Nếu thay đổi output của hàm, báo cho người phụ trách dashboard để tránh lỗi tích hợp.
"""
import pandas as pd

from src.data.db_connection import get_connection


def load_table(table_name):
    """
    Đọc toàn bộ một bảng trong database.

    Input:
        table_name: tên bảng, ví dụ "Sales", "Product", "Region"

    Output:
        pandas DataFrame
    """
    conn = get_connection()

    query = f"SELECT * FROM {table_name};"
    df = pd.read_sql_query(query, conn)

    conn.close()
    return df


def load_query(query):
    """
    Chạy một câu SQL bất kỳ và trả về DataFrame.

    Input:
        query: câu SQL dạng string

    Output:
        pandas DataFrame
    """
    conn = get_connection()

    df = pd.read_sql_query(query, conn)

    conn.close()
    return df


def load_sales_detail():
    """
    Đọc view v_sales_detail.

    View này thường dùng nhiều nhất vì đã join sẵn:
    Sales + Product + Region + Reseller + Salesperson

    Output:
        pandas DataFrame
    """
    query = """
    SELECT *
    FROM v_sales_detail;
    """

    return load_query(query)


def main():
    """
    Hàm test nhanh file load_data.py.
    Chạy bằng lệnh:

        python -m src.data.load_data
    """
    print("Test đọc bảng Sales:")
    sales_df = load_table("Sales")
    print(sales_df.head())

    print("\nSố dòng của bảng Sales:")
    print(len(sales_df))

    print("\nTest đọc view v_sales_detail:")
    sales_detail_df = load_sales_detail()
    print(sales_detail_df.head())

    print("\nDanh sách cột trong v_sales_detail:")
    print(sales_detail_df.columns.tolist())


if __name__ == "__main__":
    main()