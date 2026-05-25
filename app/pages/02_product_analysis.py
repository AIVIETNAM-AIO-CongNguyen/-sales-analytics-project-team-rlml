import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from src.data.db_connection import get_connection
from src.analysis.product_analysis import (
    get_revenue_profit_by_subcategory,
    get_revenue_profit_by_category,
    get_revenue_by_category,
    get_aov_by_category,
    get_profit_orders_subcategory,
    get_profit_orders_category,
    get_top_products_by_revenue,
    get_bottom_products_by_revenue,
)


def _render_app_styles():
    st.markdown(
        """
        <style>
        .block-container {
            padding-bottom: 2rem;
            padding-left: 1rem;
            padding-right: 1rem;
        }

        .js-plotly-plot .legend {
            position: static !important;
            left: 0 !important;
            top: 0 !important;
            transform: none !important;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _get_filter_options(conn):
    years_df = pd.read_sql_query(
        """
        SELECT DISTINCT strftime('%Y', OrderDate) AS year
        FROM v_sales_detail
        WHERE OrderDate IS NOT NULL
        ORDER BY year
        """,
        conn,
    )
    markets_df = pd.read_sql_query(
        """
        SELECT DISTINCT Region AS market
        FROM v_sales_detail
        WHERE Region IS NOT NULL
        ORDER BY market
        """,
        conn,
    )
    categories_df = pd.read_sql_query(
        """
        SELECT DISTINCT Category AS category
        FROM v_sales_detail
        WHERE Category IS NOT NULL
        ORDER BY category
        """,
        conn,
    )

    return {
        "years": years_df["year"].dropna().astype(str).tolist(),
        "markets": markets_df["market"].dropna().astype(str).tolist(),
        "categories": categories_df["category"].dropna().astype(str).tolist(),
    }


def _render_sidebar_mode(filter_options):
    with st.sidebar.expander("📦 Product Analyst", expanded=False):
        view_mode = st.radio(
            "Choose view:",
            [
                "📊 Dashboard",
                "📈 Revenue & Profit",
                "🍩 Revenue / AOV",
                "🫧 Profit & Orders",
                "🏆 Products by Revenue",
            ],
            label_visibility="collapsed",
        )

    st.sidebar.markdown("---")
    st.sidebar.subheader("🔧 Common Filters")

    year_options = ["All"] + filter_options["years"]
    market_options = ["All"] + filter_options["markets"]
    category_options = ["All"] + filter_options["categories"]

    selected_year = st.sidebar.selectbox("Year", year_options, index=0)
    selected_market = st.sidebar.selectbox("Market", market_options, index=0)
    selected_category = st.sidebar.selectbox("Category", category_options, index=0)

    year_filter = None if selected_year == "All" else selected_year
    market_filter = None if selected_market == "All" else selected_market
    category_filter = None if selected_category == "All" else selected_category

    return view_mode, year_filter, market_filter, category_filter


def _plot_revenue_profit(conn, year_filter, market_filter, category_filter, level_choice, height=500):
    if level_choice == "Sub-Category":
        plot_df = get_revenue_profit_by_subcategory(conn, year_filter, market_filter, category_filter).rename(
            columns={"subcategory": "dimension"}
        )
        y_axis_title = "Sub-Category"
    else:
        plot_df = get_revenue_profit_by_category(conn, year_filter, market_filter, category_filter).rename(
            columns={"category": "dimension"}
        )
        y_axis_title = "Category"

    if plot_df.empty:
        return None

    sub_df_plot = plot_df.sort_values("revenue")
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=sub_df_plot["revenue"],
            y=sub_df_plot["dimension"],
            orientation="h",
            name="Revenue",
            text=sub_df_plot["revenue"].apply(lambda x: f"${x/1000:,.0f}K"),
            textposition="inside",
        )
    )
    fig.add_trace(
        go.Bar(
            x=sub_df_plot["profit"],
            y=sub_df_plot["dimension"],
            orientation="h",
            name="Profit",
            text=sub_df_plot["profit"].apply(lambda x: f"{x/1000:,.0f}K"),
            textposition="inside",
        )
    )
    fig.update_layout(
        barmode="relative",
        height=900, # TĂNG CHIỀU CAO: Đổi từ height (biến truyền vào mặc định 500) lên khoảng 700 - 800 để các cột có thêm không gian giãn ra.
        bargap=0.15, # THÊM DÒNG NÀY: Chỉnh khoảng cách giữa các cột. Số càng nhỏ (ví dụ 0.1) thì cột càng dày, mặc định của Plotly thường là 0.2.
        xaxis_title="Value",
        yaxis_title=y_axis_title,
        xaxis=dict(zeroline=True, zerolinewidth=1, zerolinecolor="gray", showgrid=True),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
    )
    return fig


def _plot_donut(conn, year_filter, market_filter, category_filter, metric_choice, height=500):
    cat_df = get_revenue_by_category(conn, year_filter, market_filter, category_filter)
    aov_df = get_aov_by_category(conn, year_filter, market_filter, category_filter)

    if metric_choice == "Revenue":
        df_plot = cat_df.copy()
        values_col = "revenue"
        names_col = "category"
        title_suffix = "Revenue"
    else:
        df_plot = aov_df.copy()
        values_col = "AOV"
        title_suffix = "AOV"
        if "category" in df_plot.columns:
            names_col = "category"
        elif "Category" in df_plot.columns:
            names_col = "Category"
        else:
            names_col = df_plot.columns[0]

    if df_plot.empty:
        return None

    fig = px.pie(df_plot, names=names_col, values=values_col, hole=0.45)
    fig.update_traces(textinfo="percent+label")
    fig.update_layout(height=height)
    return fig


def _plot_bubble(conn, year_filter, market_filter, category_filter, bubble_level, height=500):
    if bubble_level == "Sub-Category":
        bubble_df = get_profit_orders_subcategory(conn, year_filter, market_filter, category_filter).rename(
            columns={"subcategory": "dimension"}
        )
    else:
        bubble_df = get_profit_orders_category(conn, year_filter, market_filter, category_filter).rename(
            columns={"category": "dimension"}
        )

    if bubble_df.empty:
        return None

    bubble_df_plot = bubble_df.copy()
    top10_idx = bubble_df_plot["revenue"].nlargest(10).index
    bubble_df_plot["label"] = ""
    bubble_df_plot.loc[top10_idx, "label"] = bubble_df_plot.loc[top10_idx, "dimension"]

    fig = px.scatter(
        bubble_df_plot,
        x="total_orders",
        y="profit",
        size="revenue",
        color="dimension",
        text="label",
        hover_data=["dimension", "revenue", "profit", "total_orders"],
        size_max=60,
    )
    fig.update_traces(textposition="bottom center", textfont=dict(size=9))

    min_orders = bubble_df_plot["total_orders"].min()
    max_orders = bubble_df_plot["total_orders"].max()
    orders_span = max_orders - min_orders
    x_padding = orders_span * 0.18 if orders_span > 0 else max(abs(max_orders), 1) * 0.18
    x_axis_min = max(0, min_orders - x_padding)
    x_axis_max = max_orders + x_padding

    min_profit = bubble_df_plot["profit"].min()
    max_profit = bubble_df_plot["profit"].max()
    profit_span = max_profit - min_profit
    y_padding = profit_span * 0.4 if profit_span > 0 else max(abs(max_profit), 1) * 0.18
    y_axis_min = min(min_profit, 0) - y_padding
    y_axis_max = max(max_profit, 0) + y_padding

    if y_axis_min < 0:
        fig.add_hrect(
            y0=y_axis_min,
            y1=0,
            fillcolor="rgba(255, 99, 71, 0.12)",
            line_width=0,
            layer="below",
        )

    median_orders = bubble_df_plot["total_orders"].median()
    median_profit = bubble_df_plot["profit"].median()
    fig.add_vline(x=median_orders, line=dict(dash="dash", color="gray"))
    fig.add_hline(y=median_profit, line=dict(dash="dash", color="gray"))

    fig.update_layout(
        xaxis_title="Total Orders",
        yaxis_title="Profit",
        height=height,
        xaxis=dict(range=[x_axis_min, x_axis_max]),
        yaxis=dict(range=[y_axis_min, y_axis_max]),
        # Thêm lề trên (top margin) để đẩy vùng vẽ biểu đồ xuống
        margin=dict(t=120), 
        legend=dict(
            orientation="h",   # Nằm ngang
            yanchor="bottom",  # Neo bằng mép dưới của legend
            y=1.05,            # Đặt y > 1 để legend nằm hẳn lên không gian phía trên biểu đồ
            xanchor="left",
            x=0,
            title=""           # Bỏ tiêu đề nhỏ của legend cho gọn
        ),
    )
    return fig


def _plot_products(conn, year_filter, market_filter, category_filter, product_rank, height=500):
    if product_rank == "Top 10":
        prod_df = get_top_products_by_revenue(conn, year_filter, market_filter, category_filter, top_n=10)
        chart_title = "Top 10 Products by Revenue"
    else:
        prod_df = get_bottom_products_by_revenue(conn, year_filter, market_filter, category_filter, bottom_n=10)
        chart_title = "Bottom 10 Products by Revenue"

    if prod_df.empty:
        return None

    prod_plot = prod_df.sort_values("revenue")
    fig = px.bar(prod_plot, x="revenue", y="product", orientation="h")
    fig.update_layout(height=height, xaxis_title="Revenue", yaxis_title="Product")
    return fig


def main():
    st.set_page_config(layout="wide", page_title="Product Analyst", page_icon="📦")
    _render_app_styles()
    st.title("Product Analyst")

    conn = get_connection()
    filter_options = _get_filter_options(conn)
    view_mode, year_filter, market_filter, category_filter = _render_sidebar_mode(filter_options)

    if view_mode == "📊 Dashboard":
        # Row 1: Chart 1 - full width
        st.markdown("#### 1. Revenue and Profit")
        level_choice = st.radio("Hiển thị theo:", ("Sub-Category", "Category"), horizontal=True, key="rev_profit_level", label_visibility="collapsed")
        fig1 = _plot_revenue_profit(conn, year_filter, market_filter, category_filter, level_choice, height=500)
        if fig1 is None:
            st.info("Không có dữ liệu.")
        else:
            st.plotly_chart(fig1, use_container_width=True)

        # Row 2: Chart 2 and 4
        row2_col1, row2_col2 = st.columns(2)
        with row2_col1:
            st.markdown("#### 2. Revenue / AOV by Category")
            donut_choice = st.radio("Chọn chỉ số:", ("Revenue", "AOV"), horizontal=True, key="donut_choice", label_visibility="collapsed")
            fig2 = _plot_donut(conn, year_filter, market_filter, category_filter, donut_choice, height=500)
            if fig2 is None:
                st.info("Không có dữ liệu Category/AOV.")
            else:
                st.plotly_chart(fig2, use_container_width=True)

        with row2_col2:
            st.markdown("#### 4. Products by Revenue")
            product_rank = st.radio("Hiển thị Product theo Revenue:", ("Top 10", "Bottom 10"), horizontal=True, key="product_rank", label_visibility="collapsed")
            fig4 = _plot_products(conn, year_filter, market_filter, category_filter, product_rank, height=500)
            if fig4 is None:
                st.info("Không có dữ liệu Products.")
            else:
                st.plotly_chart(fig4, use_container_width=True)

        # Row 3: Chart 3 - full width
        st.markdown("#### 3. Profit & Total Orders (Bubble)")
        bubble_level = st.radio("Mức hiển thị Bubble:", ("Sub-Category", "Category"), horizontal=True, key="bubble_level", label_visibility="collapsed")
        fig3 = _plot_bubble(conn, year_filter, market_filter, category_filter, bubble_level, height=500)
        if fig3 is None:
            st.info("Không có dữ liệu để vẽ Bubble Chart.")
        else:
            st.plotly_chart(fig3, use_container_width=True)

    elif view_mode == "📈 Revenue & Profit":
        st.subheader("Revenue and Profit (Detail)")
        level_choice = st.radio("Hiển thị theo:", ("Sub-Category", "Category"), horizontal=True, key="rev_profit_level_detail", label_visibility="collapsed")
        fig = _plot_revenue_profit(conn, year_filter, market_filter, category_filter, level_choice, height=700)
        if fig is None:
            st.info("Không có dữ liệu.")
        else:
            st.plotly_chart(fig, use_container_width=True)

    elif view_mode == "🍩 Revenue / AOV":
        st.subheader("Revenue / AOV by Category (Detail)")
        donut_choice = st.radio("Chọn chỉ số:", ("Revenue", "AOV"), horizontal=True, key="donut_choice_detail", label_visibility="collapsed")
        fig = _plot_donut(conn, year_filter, market_filter, category_filter, donut_choice, height=700)
        if fig is None:
            st.info("Không có dữ liệu Category/AOV.")
        else:
            st.plotly_chart(fig, use_container_width=True)

    elif view_mode == "🫧 Profit & Orders":
        st.subheader("Profit & Total Orders (Detail)")
        bubble_level = st.radio("Mức hiển thị Bubble:", ("Sub-Category", "Category"), horizontal=True, key="bubble_level_detail", label_visibility="collapsed")
        fig = _plot_bubble(conn, year_filter, market_filter, category_filter, bubble_level, height=700)
        if fig is None:
            st.info("Không có dữ liệu để vẽ Bubble Chart.")
        else:
            st.plotly_chart(fig, use_container_width=True)

    elif view_mode == "🏆 Products by Revenue":
        st.subheader("Products by Revenue (Detail)")
        product_rank = st.radio("Hiển thị Product theo Revenue:", ("Top 10", "Bottom 10"), horizontal=True, key="product_rank_detail", label_visibility="collapsed")
        fig = _plot_products(conn, year_filter, market_filter, category_filter, product_rank, height=700)
        if fig is None:
            st.info("Không có dữ liệu Products.")
        else:
            st.plotly_chart(fig, use_container_width=True)

    conn.close()


main()
