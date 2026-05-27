# Import Path để xử lý đường dẫn thư mục và file.
from pathlib import Path

# Import matplotlib để vẽ biểu đồ.
import matplotlib.pyplot as plt

# Import các hàm phân tích từ file region_product_analysis.py.
from src.analysis.region_product_analysis import (
    get_revenue_by_region,
    get_top_regions,
    get_bottom_regions,
    get_top_products,
    get_bottom_products,
    get_revenue_by_category,
)

# Import hàm kết nối database.
from src.data.db_connection import get_connection


def get_output_dir():
    """
    Mục đích:
        Tạo và trả về thư mục lưu biểu đồ.

    Input:
        Không có input.

    Output:
        Path tới thư mục:
            reports/figures/region_product/

    Ghi chú:
        Nếu thư mục chưa tồn tại, hàm sẽ tự tạo.
    """

    # Lấy đường dẫn gốc project.
    # File này nằm ở src/visualization/, nên parents[2] là thư mục gốc project.
    project_root = Path(__file__).resolve().parents[2]

    # Tạo đường dẫn tới thư mục lưu hình.
    output_dir = project_root / "reports" / "figures" / "region_product"

    # Tạo thư mục nếu chưa tồn tại.
    output_dir.mkdir(parents=True, exist_ok=True)

    # Trả về đường dẫn thư mục.
    return output_dir


def plot_revenue_by_region(df, output_path=None):
    """
    Mục đích:
        Vẽ biểu đồ doanh thu theo khu vực.

    Input:
        df:
            DataFrame gồm 2 cột:
                region
                revenue

        output_path:
            Đường dẫn file ảnh muốn lưu.
            Nếu không truyền, hàm chỉ hiển thị biểu đồ khi chạy trong notebook.

    Output:
        Nếu có output_path:
            Lưu biểu đồ thành file .png.
        Nếu không có output_path:
            Trả về figure để notebook có thể hiển thị.
    """

    # Tạo figure và axis cho biểu đồ.
    fig, ax = plt.subplots(figsize=(10, 6))

    # Vẽ bar chart với trục x là region, trục y là revenue.
    ax.bar(df["region"], df["revenue"])

    # Đặt tiêu đề biểu đồ.
    ax.set_title("Revenue by Region")

    # Đặt tên trục x.
    ax.set_xlabel("Region")

    # Đặt tên trục y.
    ax.set_ylabel("Revenue")

    # Xoay nhãn trục x để dễ đọc.
    plt.xticks(rotation=45, ha="right")

    # Tự căn layout để chữ không bị cắt.
    plt.tight_layout()

    # Nếu có đường dẫn output_path thì lưu hình.
    if output_path is not None:
        fig.savefig(output_path, dpi=300, bbox_inches="tight")

    # Trả figure cho nơi gọi.
    return fig


def plot_top_regions(df, output_path=None):
    """
    Mục đích:
        Vẽ biểu đồ top khu vực có doanh thu cao nhất.

    Input:
        df:
            DataFrame gồm 2 cột:
                region
                revenue

        output_path:
            Đường dẫn lưu ảnh.

    Output:
        matplotlib Figure.
    """

    # Tạo figure.
    fig, ax = plt.subplots(figsize=(10, 6))

    # Vẽ bar chart.
    ax.bar(df["region"], df["revenue"])

    # Đặt tiêu đề.
    ax.set_title("Top Regions by Revenue")

    # Đặt nhãn trục x.
    ax.set_xlabel("Region")

    # Đặt nhãn trục y.
    ax.set_ylabel("Revenue")

    # Xoay tên region.
    plt.xticks(rotation=45, ha="right")

    # Căn layout.
    plt.tight_layout()

    # Lưu hình nếu có output_path.
    if output_path is not None:
        fig.savefig(output_path, dpi=300, bbox_inches="tight")

    # Trả figure.
    return fig


def plot_bottom_regions(df, output_path=None):
    """
    Mục đích:
        Vẽ biểu đồ bottom khu vực có doanh thu thấp nhất.

    Input:
        df:
            DataFrame gồm 2 cột:
                region
                revenue

    Output:
        matplotlib Figure hoặc file ảnh .png.
    """

    # Tạo figure.
    fig, ax = plt.subplots(figsize=(10, 6))

    # Vẽ bar chart.
    ax.bar(df["region"], df["revenue"])

    # Đặt tiêu đề.
    ax.set_title("Bottom Regions by Revenue")

    # Đặt nhãn trục x.
    ax.set_xlabel("Region")

    # Đặt nhãn trục y.
    ax.set_ylabel("Revenue")

    # Xoay nhãn.
    plt.xticks(rotation=45, ha="right")

    # Căn layout.
    plt.tight_layout()

    # Lưu ảnh nếu có đường dẫn.
    if output_path is not None:
        fig.savefig(output_path, dpi=300, bbox_inches="tight")

    # Trả figure.
    return fig


def plot_top_products(df, output_path=None):
    """
    Mục đích:
        Vẽ biểu đồ top sản phẩm có doanh thu cao nhất.

    Input:
        df:
            DataFrame gồm 2 cột:
                product
                revenue

        output_path:
            Đường dẫn file ảnh.

    Output:
        matplotlib Figure hoặc file ảnh .png.
    """

    # Tạo figure.
    fig, ax = plt.subplots(figsize=(12, 7))

    # Vẽ horizontal bar chart.
    # Bar ngang phù hợp với tên sản phẩm dài.
    ax.barh(df["product"], df["revenue"])

    # Đảo chiều trục y để sản phẩm top 1 nằm trên cùng.
    ax.invert_yaxis()

    # Đặt tiêu đề.
    ax.set_title("Top Products by Revenue")

    # Đặt nhãn trục x.
    ax.set_xlabel("Revenue")

    # Đặt nhãn trục y.
    ax.set_ylabel("Product")

    # Căn layout.
    plt.tight_layout()

    # Lưu hình nếu có output_path.
    if output_path is not None:
        fig.savefig(output_path, dpi=300, bbox_inches="tight")

    # Trả figure.
    return fig


def plot_bottom_products(df, output_path=None):
    """
    Mục đích:
        Vẽ biểu đồ bottom sản phẩm có doanh thu thấp nhất.

    Input:
        df:
            DataFrame gồm 2 cột:
                product
                revenue

        output_path:
            Đường dẫn file ảnh.

    Output:
        matplotlib Figure hoặc file ảnh .png.
    """

    # Tạo figure.
    fig, ax = plt.subplots(figsize=(12, 7))

    # Vẽ bar ngang vì tên product thường dài.
    ax.barh(df["product"], df["revenue"])

    # Đảo chiều để item đầu tiên nằm trên cùng.
    ax.invert_yaxis()

    # Đặt tiêu đề.
    ax.set_title("Bottom Products by Revenue")

    # Đặt nhãn trục x.
    ax.set_xlabel("Revenue")

    # Đặt nhãn trục y.
    ax.set_ylabel("Product")

    # Căn layout.
    plt.tight_layout()

    # Lưu hình nếu có output_path.
    if output_path is not None:
        fig.savefig(output_path, dpi=300, bbox_inches="tight")

    # Trả figure.
    return fig


def plot_revenue_by_category(df, output_path=None):
    """
    Mục đích:
        Vẽ biểu đồ doanh thu theo Category.

    Input:
        df:
            DataFrame gồm 2 cột:
                category
                revenue

    Output:
        matplotlib Figure hoặc file ảnh .png.
    """

    # Tạo figure.
    fig, ax = plt.subplots(figsize=(10, 6))

    # Vẽ bar chart.
    ax.bar(df["category"], df["revenue"])

    # Đặt tiêu đề.
    ax.set_title("Revenue by Category")

    # Đặt nhãn trục x.
    ax.set_xlabel("Category")

    # Đặt nhãn trục y.
    ax.set_ylabel("Revenue")

    # Xoay nhãn category nếu cần.
    plt.xticks(rotation=45, ha="right")

    # Căn layout.
    plt.tight_layout()

    # Lưu hình nếu có đường dẫn.
    if output_path is not None:
        fig.savefig(output_path, dpi=300, bbox_inches="tight")

    # Trả figure.
    return fig


def main():
    """
    Mục đích:
        Test nhanh toàn bộ biểu đồ của TV3.

    Cách chạy:
        Đứng ở thư mục gốc project rồi chạy:

        python -m src.visualization.region_product_charts

    Output:
        Tạo các file ảnh trong:
            reports/figures/region_product/
    """

    # Tạo kết nối database.
    conn = get_connection()

    # Lấy thư mục output.
    output_dir = get_output_dir()

    # Lấy dữ liệu revenue by region.
    region_df = get_revenue_by_region(conn)

    # Lấy dữ liệu top region.
    top_regions_df = get_top_regions(conn, top_n=5)

    # Lấy dữ liệu bottom region.
    bottom_regions_df = get_bottom_regions(conn, bottom_n=5)

    # Lấy dữ liệu top product.
    top_products_df = get_top_products(conn, top_n=10)

    # Lấy dữ liệu bottom product.
    bottom_products_df = get_bottom_products(conn, bottom_n=10)

    # Lấy dữ liệu category.
    category_df = get_revenue_by_category(conn)

    # Vẽ và lưu biểu đồ revenue by region.
    plot_revenue_by_region(
        region_df,
        output_path=output_dir / "revenue_by_region.png",
    )

    # Vẽ và lưu biểu đồ top region.
    plot_top_regions(
        top_regions_df,
        output_path=output_dir / "top_regions.png",
    )

    # Vẽ và lưu biểu đồ bottom region.
    plot_bottom_regions(
        bottom_regions_df,
        output_path=output_dir / "bottom_regions.png",
    )

    # Vẽ và lưu biểu đồ top product.
    plot_top_products(
        top_products_df,
        output_path=output_dir / "top_products.png",
    )

    # Vẽ và lưu biểu đồ bottom product.
    plot_bottom_products(
        bottom_products_df,
        output_path=output_dir / "bottom_products.png",
    )

    # Vẽ và lưu biểu đồ revenue by category.
    plot_revenue_by_category(
        category_df,
        output_path=output_dir / "revenue_by_category.png",
    )

    # Đóng kết nối database.
    conn.close()

    # Đóng toàn bộ figure để tránh tốn RAM.
    plt.close("all")

    # In thông báo hoàn thành.
    print(f"Đã lưu biểu đồ vào thư mục: {output_dir}")


# Chỉ chạy main() khi file này được chạy trực tiếp.
if __name__ == "__main__":
    main()