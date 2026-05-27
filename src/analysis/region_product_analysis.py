
# FILE NÀY LÀM MẪU NÈ !!!

# Import pandas để đọc kết quả SQL thành DataFrame.
import pandas as pd


def get_revenue_by_region(conn):
    """
    Mục đích:
        Tính tổng doanh thu theo từng khu vực.

    Input:
        conn:
            Kết nối SQLite database.
            Lấy từ hàm get_connection() trong src/data/db_connection.py

    Output:
        pandas DataFrame gồm 2 cột:
            region:
                Tên khu vực.
            revenue:
                Tổng doanh thu của khu vực đó.

    Ví dụ output:
        region        revenue
        Southwest     1234567.89
        Northwest      987654.32
    """

    # Câu SQL tính doanh thu theo Region.
    query = """
    SELECT
        Region AS region,
        SUM(Sales) AS revenue
    FROM v_sales_detail
    GROUP BY Region
    ORDER BY revenue DESC;
    """

    # Chạy SQL và đưa kết quả về DataFrame.
    df = pd.read_sql_query(query, conn)

    # Trả DataFrame cho nơi gọi hàm.
    return df


def get_top_regions(conn, top_n=5):
    """
    Mục đích:
        Lấy top N khu vực có doanh thu cao nhất.

    Input:
        conn:
            Kết nối SQLite database.
        top_n:
            Số lượng khu vực muốn lấy.
            Mặc định là 5.

    Output:
        pandas DataFrame gồm 2 cột:
            region
            revenue
    """
    # Đảm bảo top_n là số nguyên.
    top_n = int(top_n)

    # Câu SQL lấy top N region theo revenue giảm dần.
    query = """
    SELECT
        Region AS region,
        SUM(Sales) AS revenue
    FROM v_sales_detail
    GROUP BY Region
    ORDER BY revenue DESC
    LIMIT ?;
    """

    # Truyền top_n vào dấu ? để tránh nối chuỗi SQL trực tiếp.
    df = pd.read_sql_query(query, conn, params=(top_n,))

    # Trả kết quả.
    return df


def get_bottom_regions(conn, bottom_n=5):
    """
    Mục đích:
        Lấy bottom N khu vực có doanh thu thấp nhất.

    Input:
        conn:
            Kết nối SQLite database.
        bottom_n:
            Số lượng khu vực muốn lấy.
            Mặc định là 5.

    Output:
        pandas DataFrame gồm 2 cột:
            region
            revenue
    """

    # Đảm bảo bottom_n là số nguyên.
    bottom_n = int(bottom_n)

    # Câu SQL lấy các khu vực có doanh thu thấp nhất.
    query = """
    SELECT
        Region AS region,
        SUM(Sales) AS revenue
    FROM v_sales_detail
    GROUP BY Region
    ORDER BY revenue ASC
    LIMIT ?;
    """

    # Chạy query với tham số bottom_n.
    df = pd.read_sql_query(query, conn, params=(bottom_n,))

    # Trả DataFrame.
    return df


def get_revenue_by_product(conn):
    """
    Mục đích:
        Tính tổng doanh thu theo từng sản phẩm.

    Input:
        conn:
            Kết nối SQLite database.

    Output:
        pandas DataFrame gồm 2 cột:
            product:
                Tên sản phẩm.
            revenue:
                Tổng doanh thu của sản phẩm.
    """

    # SQL tính doanh thu theo Product.
    query = """
    SELECT
        Product AS product,
        SUM(Sales) AS revenue
    FROM v_sales_detail
    GROUP BY Product
    ORDER BY revenue DESC;
    """

    # Chạy SQL.
    df = pd.read_sql_query(query, conn)

    # Trả kết quả.
    return df


def get_top_products(conn, top_n=10):
    """
    Mục đích:
        Lấy top N sản phẩm có doanh thu cao nhất.

    Input:
        conn:
            Kết nối SQLite database.
        top_n:
            Số lượng sản phẩm muốn lấy.
            Mặc định là 10.

    Output:
        pandas DataFrame gồm 2 cột:
            product
            revenue
    """

    # Đảm bảo top_n là số nguyên.
    top_n = int(top_n)

    # SQL lấy top sản phẩm theo revenue.
    query = """
    SELECT
        Product AS product,
        SUM(Sales) AS revenue
    FROM v_sales_detail
    GROUP BY Product
    ORDER BY revenue DESC
    LIMIT ?;
    """

    # Chạy SQL với LIMIT = top_n.
    df = pd.read_sql_query(query, conn, params=(top_n,))

    # Trả kết quả.
    return df


def get_bottom_products(conn, bottom_n=10):
    """
    Mục đích:
        Lấy bottom N sản phẩm có doanh thu thấp nhất.

    Input:
        conn:
            Kết nối SQLite database.
        bottom_n:
            Số lượng sản phẩm muốn lấy.
            Mặc định là 10.

    Output:
        pandas DataFrame gồm 2 cột:
            product
            revenue
    """

    # Đảm bảo bottom_n là số nguyên.
    bottom_n = int(bottom_n)

    # SQL lấy các sản phẩm có doanh thu thấp nhất.
    query = """
    SELECT
        Product AS product,
        SUM(Sales) AS revenue
    FROM v_sales_detail
    GROUP BY Product
    ORDER BY revenue ASC
    LIMIT ?;
    """

    # Chạy SQL.
    df = pd.read_sql_query(query, conn, params=(bottom_n,))

    # Trả kết quả.
    return df


def get_revenue_by_region_product(conn):
    """
    Mục đích:
        Tính doanh thu theo từng cặp Region - Product.

    Input:
        conn:
            Kết nối SQLite database.

    Output:
        pandas DataFrame gồm 3 cột:
            region:
                Tên khu vực.
            product:
                Tên sản phẩm.
            revenue:
                Doanh thu của sản phẩm trong khu vực đó.

    Dùng để trả lời:
        Trong từng khu vực, sản phẩm nào đóng góp doanh thu cao?
    """

    # SQL group theo cả Region và Product.
    query = """
    SELECT
        Region AS region,
        Product AS product,
        SUM(Sales) AS revenue
    FROM v_sales_detail
    GROUP BY Region, Product
    ORDER BY region ASC, revenue DESC;
    """

    # Chạy query.
    df = pd.read_sql_query(query, conn)

    # Trả kết quả.
    return df


def get_revenue_by_category(conn):
    """
    Mục đích:
        Tính doanh thu theo Category.

    Input:
        conn:
            Kết nối SQLite database.

    Output:
        pandas DataFrame gồm 2 cột:
            category
            revenue

    Ghi chú:
        Hàm này không bắt buộc, nhưng rất hữu ích khi viết insight.
    """

    # SQL tính doanh thu theo Category.
    query = """
    SELECT
        Category AS category,
        SUM(Sales) AS revenue
    FROM v_sales_detail
    GROUP BY Category
    ORDER BY revenue DESC;
    """

    # Chạy SQL.
    df = pd.read_sql_query(query, conn)

    # Trả kết quả.
    return df


def get_revenue_by_subcategory(conn):
    """
    Mục đích:
        Tính doanh thu theo Subcategory.

    Input:
        conn:
            Kết nối SQLite database.

    Output:
        pandas DataFrame gồm 2 cột:
            subcategory
            revenue
    """

    # SQL tính doanh thu theo Subcategory.
    query = """
    SELECT
        Subcategory AS subcategory,
        SUM(Sales) AS revenue
    FROM v_sales_detail
    GROUP BY Subcategory
    ORDER BY revenue DESC;
    """

    # Chạy SQL.
    df = pd.read_sql_query(query, conn)

    # Trả kết quả.
    return df


def main():
    """
    Mục đích:
        Test nhanh toàn bộ hàm trong file này.

    Cách chạy:
        Đứng ở thư mục gốc project rồi chạy:

        python -m src.analysis.region_product_analysis

    Nếu chạy đúng:
        Terminal sẽ in ra các bảng kết quả.
    """

    # Import hàm kết nối database.
    # Import đặt trong main để tránh lỗi vòng lặp import khi cần.
    from src.data.db_connection import get_connection

    # Tạo kết nối tới database.
    conn = get_connection()

    # Test hàm doanh thu theo region.
    print("\n=== Revenue by Region ===")
    print(get_revenue_by_region(conn))

    # Test hàm top region.
    print("\n=== Top Regions ===")
    print(get_top_regions(conn, top_n=5))

    # Test hàm bottom region.
    print("\n=== Bottom Regions ===")
    print(get_bottom_regions(conn, bottom_n=5))

    # Test hàm top product.
    print("\n=== Top Products ===")
    print(get_top_products(conn, top_n=10))

    # Test hàm bottom product.
    print("\n=== Bottom Products ===")
    print(get_bottom_products(conn, bottom_n=10))

    # Test hàm region-product.
    print("\n=== Revenue by Region and Product ===")
    print(get_revenue_by_region_product(conn).head(20))

    # Test hàm category.
    print("\n=== Revenue by Category ===")
    print(get_revenue_by_category(conn))

    # Đóng kết nối database sau khi test xong.
    conn.close()


# Chỉ chạy main() khi file này được chạy trực tiếp.
# Nếu file này được import ở notebook hoặc file khác, main() sẽ không tự chạy.
if __name__ == "__main__":
    main()