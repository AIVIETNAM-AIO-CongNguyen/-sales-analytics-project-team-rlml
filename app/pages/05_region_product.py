import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '../..')))

import streamlit as st

from src.data.db_connection import get_connection
from src.analysis.region_product_analysis import (
    get_revenue_by_region,
    get_top_products,
    get_bottom_products,
    get_revenue_by_category,
)


def main():
    """
    Trang Streamlit cho phân tích Region + Product.

    Input:
        Không nhập trực tiếp từ terminal.
        Người dùng thao tác trên giao diện Streamlit.

    Output:
        Giao diện gồm:
            - Bảng Revenue by Region
            - Biểu đồ Revenue by Region
            - Bảng Top Products
            - Biểu đồ Top Products
            - Bảng Bottom Products
            - Biểu đồ Revenue by Category
    """

    st.title("Region + Product Analysis")

    st.write(
        """
        Trang này dùng để phân tích doanh thu theo khu vực và sản phẩm.
        
        Công thức:
        Revenue = SUM(Sales)
        """
    )

    conn = get_connection()

    st.header("1. Revenue by Region")

    region_df = get_revenue_by_region(conn)

    st.dataframe(region_df)

    st.bar_chart(
        region_df.set_index("region")["revenue"]
    )

    st.header("2. Top Products by Revenue")

    top_n = st.slider(
        "Chọn số lượng sản phẩm top muốn xem",
        min_value=5,
        max_value=20,
        value=10,
    )

    top_products_df = get_top_products(conn, top_n=top_n)

    st.dataframe(top_products_df)

    st.bar_chart(
        top_products_df.set_index("product")["revenue"]
    )

    st.header("3. Bottom Products by Revenue")

    bottom_products_df = get_bottom_products(conn, bottom_n=top_n)

    st.dataframe(bottom_products_df)

    st.bar_chart(
        bottom_products_df.set_index("product")["revenue"]
    )

    st.header("4. Revenue by Category")

    category_df = get_revenue_by_category(conn)

    st.dataframe(category_df)

    st.bar_chart(
        category_df.set_index("category")["revenue"]
    )

    conn.close()


if __name__ == "__main__":
    main()