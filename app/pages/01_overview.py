import streamlit as st
import pandas as pd

from src.analysis.sale_performance import (
    get_kpis,
    get_kpis_growth,
    revenue_profit_over_time,
    revenue_by_region,
    revenue_trend_by_category,
    orders_and_aov_over_time,
    revenue_growth_by_region,
    revenue_by_market_and_category,
    query_sql,
    query_sql_params,
)

from src.visualization.revenue_charts import (
    combo_revenue_profit,
    donut_revenue_by_region,
    revenue_trend_by_category as viz_revenue_trend_by_category,
    orders_and_aov_combo,
    revenue_growth_bar,
    revenue_by_market_category_100pct,
)


def get_filter_options():
    years_df = query_sql(
        """
        SELECT DISTINCT strftime('%Y', OrderDate) AS year
        FROM Sales
        WHERE OrderDate IS NOT NULL
        ORDER BY year;
        """
    )
    markets_df = query_sql(
        """
        SELECT DISTINCT r.Region AS market
        FROM Sales s
        LEFT JOIN Region r ON s.SalesTerritoryKey = r.SalesTerritoryKey
        WHERE r.Region IS NOT NULL
        ORDER BY market;
        """
    )
    categories_df = query_sql(
        """
        SELECT DISTINCT p.Category AS category
        FROM Sales s
        LEFT JOIN Product p ON s.ProductKey = p.ProductKey
        WHERE p.Category IS NOT NULL
        ORDER BY category;
        """
    )

    return {
        "years": years_df["year"].dropna().astype(str).tolist(),
        "markets": markets_df["market"].dropna().astype(str).tolist(),
        "categories": categories_df["category"].dropna().astype(str).tolist(),
    }


def get_kpis_safe(year=None, market=None, category=None):
    try:
        return get_kpis(year=year, market=market, category=category)
    except TypeError:
        return get_kpis()


def revenue_profit_over_time_safe(freq='Y', year=None, market=None, category=None):
    try:
        return revenue_profit_over_time(freq=freq, year=year, market=market, category=category)
    except TypeError:
        where_parts = ["s.OrderDate IS NOT NULL"]
        params = []
        if year is not None:
            where_parts.append("strftime('%Y', s.OrderDate) = ?")
            params.append(str(year))
        if market is not None:
            where_parts.append("r.Region = ?")
            params.append(market)
        if category is not None:
            where_parts.append("p.Category = ?")
            params.append(category)

        sql = f"""
        SELECT s.OrderDate, s.Sales, s.Cost, s.Quantity
        FROM Sales s
        LEFT JOIN Region r ON s.SalesTerritoryKey = r.SalesTerritoryKey
        LEFT JOIN Product p ON s.ProductKey = p.ProductKey
        WHERE {' AND '.join(where_parts)}
        """
        df = query_sql_params(sql, tuple(params))
        df["OrderDate"] = pd.to_datetime(df["OrderDate"], errors="coerce")
        if freq.upper() == "Q":
            df["period"] = df["OrderDate"].dt.to_period("Q").dt.start_time
        elif freq.upper() == "D":
            df["period"] = df["OrderDate"].dt.to_period("D").dt.start_time
        elif freq.upper() == "M":
            df["period"] = df["OrderDate"].dt.to_period("M").dt.start_time
        else:
            df["period"] = df["OrderDate"].dt.to_period("Y").dt.start_time
        agg = df.groupby("period").agg(revenue=("Sales", "sum"), cost=("Cost", "sum"), orders=("Quantity", "sum")).reset_index()
        agg["profit"] = agg["revenue"] - agg["cost"]
        agg["profit_margin"] = (agg["profit"] / agg["revenue"]).fillna(0) * 100
        return agg


def _render_app_styles():
    st.markdown(
        """
        <style>
        .block-container {
            padding-bottom: 2rem;
            padding-left: 1rem;
            padding-right: 1rem;
        }

        [data-testid="stMetric"] {
            border: 1px solid #4a4a4a;
            border-radius: 8px;
            padding: 15px;
            background-color: rgba(255, 255, 255, 0.03);
        }

        h4 {
            padding-bottom: 0px !important;
            margin-bottom: 0px !important;
        }

        .js-plotly-plot .legend {
            position: static !important;
            left: 0 !important;
            top: 0 !important;
            transform: none !important;
        }

        .plotly-container {
            position: relative;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _render_sidebar_mode(filter_options: dict):
    with st.sidebar.expander("📊 Overview", expanded=False):
        st.write("Choose a dashboard or detailed chart")
        view_mode = st.radio(
            "Choose view:",
            [
                "📊 Overview",
                "📈 Revenue & Profit",
                "💰 Revenue by Market",
                "📂 Revenue by Category",
                "📦 Orders & AOV",
                "📊 Growth by Market",
                "🎯 Market & Category",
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


def _render_overview_view(year_filter, market_filter, category_filter):
    col_title, _ = st.columns([1, 2.5])
    with col_title:
        st.title("BUSINESS OVERVIEW")

    kpis = get_kpis_safe(year=year_filter, market=market_filter, category=category_filter)
    growth = get_kpis_growth(year=year_filter, market=market_filter, category=category_filter)
    c1, c2, c3, c4, c5 = st.columns(5)

    c1.metric("Total Revenue", f"${kpis['total_revenue']/1e6:.2f}M", f"{growth['revenue_growth']:.2f}%")
    c2.metric("Total Profit", f"${kpis['total_profit']/1e6:.2f}M", f"{growth['profit_growth']:.2f}%")
    c3.metric("Total Orders", f"{kpis['total_orders']/1000:.1f}K", f"{growth['orders_growth']:.2f}%")
    c4.metric("Profit Margin", f"{kpis['profit_margin']:.2f}%", f"{growth['profit_margin_growth']:.2f}%")
    c5.metric("AOV", f"${kpis['aov']:.2f}", f"{growth['aov_growth']:.2f}%")

    st.markdown("---")

    row2_c1, row2_c2, row2_c3 = st.columns([1.5, 1, 1.3])
    with row2_c1:
        st.markdown("#### Revenue and Profit Over Time")
        ts = revenue_profit_over_time_safe(freq='Y', year=year_filter, market=market_filter, category=category_filter)
        st.plotly_chart(combo_revenue_profit(ts, date_col='period'), use_container_width=True)
    with row2_c2:
        st.markdown("#### Revenue Contribution by Market")
        rev_region = revenue_by_region(year=year_filter, market=market_filter, category=category_filter)
        st.plotly_chart(donut_revenue_by_region(rev_region), use_container_width=True)
    with row2_c3:
        st.markdown("#### Revenue Trend by Category")
        rev_cat = revenue_trend_by_category(year=year_filter, market=market_filter, category=category_filter)
        st.plotly_chart(viz_revenue_trend_by_category(rev_cat), use_container_width=True)

    st.markdown("---")

    row3_c1, row3_c2, row3_c3 = st.columns([1.5, 1, 1.3])
    with row3_c1:
        st.markdown("#### Total Orders and AOV Over Time")
        orders_aov = orders_and_aov_over_time(freq='Y', year=year_filter, market=market_filter, category=category_filter)
        st.plotly_chart(orders_and_aov_combo(orders_aov, date_col='period'), use_container_width=True)
    with row3_c2:
        st.markdown("#### Revenue Growth by Market")
        growth_df = revenue_growth_by_region(year=year_filter, market=market_filter, category=category_filter)
        st.plotly_chart(revenue_growth_bar(growth_df), use_container_width=True)
    with row3_c3:
        st.markdown("#### Revenue by Market and Category")
        market_cat = revenue_by_market_and_category(year=year_filter, market=market_filter, category=category_filter)
        st.plotly_chart(revenue_by_market_category_100pct(market_cat), use_container_width=True)


def _render_time_detail_view(year_filter, market_filter, category_filter):
    st.title("📈 Revenue & Profit over Time")
    st.caption("Full-screen chart showing revenue and profit trends.")

    ts = revenue_profit_over_time_safe(
        freq='Y',
        year=year_filter,
        market=market_filter,
        category=category_filter,
    )
    fig = combo_revenue_profit(ts, date_col='period')
    fig.update_layout(height=700)

    st.plotly_chart(fig, use_container_width=True)
    
    st.markdown("---")
    st.markdown("##### 🧾 Bảng số liệu chi tiết")
    st.dataframe(ts, use_container_width=True, height=400)


def _render_revenue_region_view(year_filter, market_filter, category_filter):
    st.title("💰 Revenue by Market")
    st.caption("Shows the revenue share by market.")

    rev_region = revenue_by_region(year=year_filter, market=market_filter, category=category_filter)
    fig = donut_revenue_by_region(rev_region)
    fig.update_layout(height=700)
    
    st.plotly_chart(fig, use_container_width=True)
    
    st.markdown("---")
    st.markdown("##### 🧾 Bảng số liệu chi tiết")
    st.dataframe(rev_region, use_container_width=True, height=400)


def _render_revenue_category_view(year_filter, market_filter, category_filter):
    st.title("📂 Revenue by Category")
    st.caption("Shows revenue trends by product category.")

    rev_cat = revenue_trend_by_category(year=year_filter, market=market_filter, category=category_filter)
    fig = viz_revenue_trend_by_category(rev_cat)
    fig.update_layout(height=700)
    
    st.plotly_chart(fig, use_container_width=True)
    
    st.markdown("---")
    st.markdown("##### 🧾 Bảng số liệu chi tiết")
    st.dataframe(rev_cat, use_container_width=True, height=400)


def _render_orders_aov_view(year_filter, market_filter, category_filter):
    st.title("📦 Orders & Average Order Value (AOV)")
    st.caption("Shows order volume and average order value over time.")

    orders_aov = orders_and_aov_over_time(freq='Y', year=year_filter, market=market_filter, category=category_filter)
    fig = orders_and_aov_combo(orders_aov, date_col='period')
    fig.update_layout(height=700)
    
    st.plotly_chart(fig, use_container_width=True)
    
    st.markdown("---")
    st.markdown("##### 🧾 Bảng số liệu chi tiết")
    st.dataframe(orders_aov, use_container_width=True, height=400)


def _render_revenue_growth_view(year_filter, market_filter, category_filter):
    st.title("📊 Growth by Market")
    st.caption("Shows revenue growth rate by market.")

    growth_df = revenue_growth_by_region(year=year_filter, market=market_filter, category=category_filter)
    fig = revenue_growth_bar(growth_df)
    fig.update_layout(height=700)
    
    st.plotly_chart(fig, use_container_width=True)
    
    st.markdown("---")
    st.markdown("##### 🧾 Bảng số liệu chi tiết")
    st.dataframe(growth_df, use_container_width=True, height=400)


def _render_market_category_view(year_filter, market_filter, category_filter):
    st.title("🎯 Market & Category")
    st.caption("Shows 100% revenue allocation by market and product category.")

    market_cat = revenue_by_market_and_category(year=year_filter, market=market_filter, category=category_filter)
    fig = revenue_by_market_category_100pct(market_cat)
    fig.update_layout(height=700)
    
    st.plotly_chart(fig, use_container_width=True)
    
    st.markdown("---")
    st.markdown("##### 🧾 Bảng số liệu chi tiết")
    st.dataframe(market_cat, use_container_width=True, height=400)


def run():
    st.set_page_config(layout="wide", page_title="Business Overview", page_icon="📊")
    _render_app_styles()

    filter_options = get_filter_options()
    view_mode, year_filter, market_filter, category_filter = _render_sidebar_mode(filter_options)

    if view_mode == "📊 Overview":
        _render_overview_view(year_filter, market_filter, category_filter)
    elif view_mode == "📈 Revenue & Profit":
        _render_time_detail_view(year_filter, market_filter, category_filter)
    elif view_mode == "💰 Revenue by Market":
        _render_revenue_region_view(year_filter, market_filter, category_filter)
    elif view_mode == "📂 Revenue by Category":
        _render_revenue_category_view(year_filter, market_filter, category_filter)
    elif view_mode == "📦 Orders & AOV":
        _render_orders_aov_view(year_filter, market_filter, category_filter)
    elif view_mode == "📊 Growth by Market":
        _render_revenue_growth_view(year_filter, market_filter, category_filter)
    elif view_mode == "🎯 Market & Category":
        _render_market_category_view(year_filter, market_filter, category_filter)


if __name__ == "__main__":
    run()
