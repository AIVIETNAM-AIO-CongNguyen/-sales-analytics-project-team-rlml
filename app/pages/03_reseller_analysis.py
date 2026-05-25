import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import re

from src.analysis.dashboard_analysis import (
    bottom_resellers_by_margin,
    bottom_resellers_by_sales,
    get_dashboard_filter_options,
    get_reseller_business_type_mix,
    get_reseller_business_type_trend,
    get_reseller_category_profit,
    get_reseller_kpis,
    get_reseller_region_business_mix_by_region,
    get_reseller_sankey_business_category_subcategory,
    get_reseller_sankey_business_to_subcategory,
    get_reseller_sankey,
    get_reseller_sankey_subcategory,
    get_reseller_subcategory_performance,
    get_reseller_summary,
    top_resellers_by_sales,
)
from src.analysis.sale_performance import get_kpis, get_kpis_growth


def _render_styles() -> None:
    st.markdown(
        """
        <style>
        .block-container {
            padding-top: 1rem;
            padding-bottom: 2rem;
            padding-left: 1rem;
            padding-right: 1rem;
        }

        [data-testid="stMetric"] {
            border: 1px solid rgba(255, 255, 255, 0.1);
            border-radius: 12px;
            padding: 14px;
            background: rgba(255, 255, 255, 0.03);
        }

        [data-testid="stHorizontalBlock"] {
            gap: 0.75rem;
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


def _format_currency(value: float) -> str:
    return f"${value / 1_000_000:.2f}M" if abs(value) >= 1_000_000 else f"${value:,.0f}"


def _format_percent(value: float) -> str:
    return f"{value:.2f}%"


def _get_dashboard_filters() -> tuple[str, str | None, str | None, str | None]:
    options = get_dashboard_filter_options()
    detail_views = [
        "Trend by Business Type",
        "Total Sales Allocation",
        "Sales and Profit by Category",
        "Sales by Region",
        "Category Treemap",
        "Sales Flow Sankey",
        "Reseller Ranking by Total Sales",
        "Reseller Ranking by Profit Margin",
    ]

    with st.sidebar.expander("🚚 Reseller Analysis", expanded=False):
        view_mode = st.radio(
            "Chọn chế độ xem",
            [
                "📊 Dashboard tổng quan",
                *detail_views,
            ],
            label_visibility="collapsed",
        )

    st.sidebar.markdown("---")
    st.sidebar.subheader("🔧 Bộ lọc chung")

    year = st.sidebar.selectbox("Year", ["All"] + options["years"], index=0)
    market = st.sidebar.selectbox("Market", ["All"] + options["markets"], index=0)
    category = st.sidebar.selectbox("Category", ["All"] + options["categories"], index=0)

    return (
        view_mode,
        None if year == "All" else year,
        None if market == "All" else market,
        None if category == "All" else category,
    )


def _plot_trend(year: str | None, market: str | None, category: str | None, metric_choice: str) -> go.Figure | None:
    df = get_reseller_business_type_trend(year=year, market=market, category=category)
    if df.empty:
        return None

    value_col = "profit" if metric_choice == "Profit" else "total_sales"
    y_title = metric_choice

    fig = go.Figure()
    for business_type in df["business_type"].dropna().unique():
        current = df.loc[df["business_type"] == business_type].sort_values("year")
        fig.add_trace(
            go.Scatter(
                x=current["year"],
                y=current[value_col],
                name=str(business_type),
                mode="lines+markers",
                line=dict(width=3),
            )
        )
    fig.update_layout(
        height=460,
        xaxis_title="Year",
        yaxis_title=y_title,
        legend=dict(orientation="h", yanchor="bottom", y=1.04, xanchor="left", x=0),
        margin=dict(t=60, b=40),
    )
    return fig


def _plot_donut(year: str | None, market: str | None, category: str | None) -> go.Figure | None:
    df = get_reseller_business_type_mix(year=year, market=market, category=category)
    if df.empty:
        return None

    fig = px.pie(df, names="business_type", values="total_sales", hole=0.48)
    fig.update_traces(textinfo="percent", textposition="inside", sort=False)
    fig.update_layout(
        height=340,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        margin=dict(t=20, b=10, l=10, r=10),
    )
    return fig


def _plot_category_cluster(
    year: str | None,
    market: str | None,
    category: str | None,
    drill_level: str,
) -> go.Figure | None:
    if drill_level == "Subcategory":
        df = get_reseller_subcategory_performance(year=year, market=market, category=category)
    else:
        df = get_reseller_category_profit(year=year, market=market, category=category)
    if df.empty:
        return None

    fig = go.Figure()
    if drill_level == "Subcategory":
        fig.add_trace(go.Bar(x=df["subcategory"], y=df["total_sales"], name="Total Sales", marker_color="#22c55e"))
        fig.add_trace(go.Bar(x=df["subcategory"], y=df["profit"], name="Profit", marker_color="#38bdf8"))
        x_title = "Product Subcategory"
    else:
        fig.add_trace(go.Bar(x=df["category"], y=df["total_sales"], name="Total Sales", marker_color="#22c55e"))
        fig.add_trace(go.Bar(x=df["category"], y=df["profit"], name="Profit", marker_color="#38bdf8"))
        x_title = "Product Category"
    fig.update_layout(
        barmode="group",
        height=460,
        xaxis_title=x_title,
        yaxis_title="Amount",
        legend=dict(orientation="h", yanchor="bottom", y=1.04, xanchor="left", x=0),
        margin=dict(t=60, b=40),
    )
    return fig


def _plot_region_stack(year: str | None, market: str | None, category: str | None) -> go.Figure | None:
    df = get_reseller_region_business_mix_by_region(year=year, market=market, category=category)
    if df.empty:
        return None

    fig = go.Figure()
    for business_type in df["business_type"].dropna().unique():
        current = df.loc[df["business_type"] == business_type].sort_values("region")
        fig.add_trace(
            go.Bar(
                y=current["region"],
                x=current["total_sales"],
                name=str(business_type),
                orientation="h",
            )
        )
    fig.update_layout(
        barmode="stack",
        height=460,
        xaxis_title="Total Sales",
        yaxis_title="Region",
        legend=dict(orientation="h", yanchor="bottom", y=1.04, xanchor="left", x=0),
        margin=dict(t=60, b=40),
    )
    return fig


def _plot_category_treemap(year: str | None, market: str | None, category: str | None) -> go.Figure | None:
    df = get_reseller_subcategory_performance(year=year, market=market, category=category)
    if df.empty:
        return None

    fig = px.treemap(
        df,
        path=[px.Constant("All Categories"), "category", "subcategory"],
        values="total_sales",
        color="profit_margin_pct",
        color_continuous_scale=[
            (0.0, "#7F1D1D"),
            (0.18, "#B91C1C"),
            (0.38, "#FCA5A5"),
            (0.50, "#FEF9C3"),
            (0.62, "#FACC15"),
            (0.78, "#A3E635"),
            (0.92, "#22C55E"),
            (1.0, "#15803D"),
        ],
        color_continuous_midpoint=0,
        hover_data={
            "category": False,
            "subcategory": False,
            "total_sales": ":,.0f",
            "profit": ":,.0f",
            "profit_margin_pct": ":.2f",
        },
    )
    fig.update_traces(root_color="rgba(0,0,0,0)", textinfo="label+percent parent")
    fig.update_layout(
        height=420,
        margin=dict(t=20, b=10, l=10, r=10),
        coloraxis_colorbar=dict(title="Profit Margin"),
    )
    return fig


def _plot_sankey(year: str | None, market: str | None, category: str | None, flow_level: str) -> go.Figure | None:
    if flow_level == "Business Type → Subcategory":
        df = get_reseller_sankey_business_to_subcategory(year=year, market=market, category=category)
    elif flow_level == "Business Type → Category → Subcategory":
        df = get_reseller_sankey_business_category_subcategory(year=year, market=market, category=category)
    elif flow_level == "Category → Subcategory":
        df = get_reseller_sankey_subcategory(year=year, market=market, category=category)
    else:
        df = get_reseller_sankey(year=year, market=market, category=category)
    if df.empty:
        return None

    sources = list(df["source"].dropna().unique())
    targets = list(df["target"].dropna().unique())
    nodes = sources + [target for target in targets if target not in sources]
    node_index = {name: idx for idx, name in enumerate(nodes)}
    palette = [
        "#1D4ED8",
        "#06B6D4",
        "#14B8A6",
        "#22C55E",
        "#84CC16",
        "#EAB308",
        "#FACC15",
        "#A78BFA",
        "#8B5CF6",
        "#0EA5E9",
        "#2563EB",
        "#10B981",
    ]
    node_colors = {name: palette[idx % len(palette)] for idx, name in enumerate(nodes)}

    def _hex_to_rgba(hex_color: str, alpha: float = 0.35) -> str:
        hex_color = hex_color.lstrip("#")
        red = int(hex_color[0:2], 16)
        green = int(hex_color[2:4], 16)
        blue = int(hex_color[4:6], 16)
        return f"rgba({red}, {green}, {blue}, {alpha})"

    link_colors = [_hex_to_rgba(node_colors[row.source], 0.42) for row in df.itertuples(index=False)]

    fig = go.Figure(
        go.Sankey(
            arrangement="snap",
            valueformat=",.0f",
            valuesuffix="",
            node=dict(
                label=nodes,
                pad=24,
                thickness=20,
                line=dict(color="rgba(255,255,255,0.35)", width=1),
                color=[node_colors[name] for name in nodes],
            ),
            link=dict(
                source=[node_index[row.source] for row in df.itertuples(index=False)],
                target=[node_index[row.target] for row in df.itertuples(index=False)],
                value=df["total_sales"].tolist(),
                color=link_colors,
                hovertemplate="%{source.label} → %{target.label}<br>Total Sales: %{value:,.0f}<extra></extra>",
            ),
        )
    )
    fig.update_layout(
        height=600,
        margin=dict(t=50, b=20, l=10, r=10),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#E5E7EB", size=12),
    )
    return fig


def _ranking_figure(df: pd.DataFrame, metric_col: str, y_col: str, color: str) -> go.Figure | None:
    if df.empty:
        return None
    fig = go.Figure(
        go.Bar(
            x=df[metric_col],
            y=df[y_col],
            orientation="h",
            marker_color=color,
            text=df[metric_col].apply(lambda value: _format_currency(value) if metric_col == "total_sales" else _format_percent(value)),
            textposition="outside",
        )
    )
    fig.update_layout(height=420, xaxis_title=metric_col.replace("_", " ").title(), yaxis_title="", margin=dict(t=50, b=40))
    return fig


def _top_bottom_data(metric: str, rank_choice: str, year: str | None, market: str | None, category: str | None) -> pd.DataFrame:
    df = get_reseller_summary(year=year, market=market, category=category)
    if df.empty:
        return df

    if metric == "sales":
        key = "total_sales"
        if rank_choice == "Bottom 10":
            df = df.loc[df["total_sales"] > 0].copy()
            return df.sort_values([key, "reseller"], ascending=[True, True]).head(10)
        return df.sort_values([key, "reseller"], ascending=[False, True]).head(10)

    key = "profit_margin_pct"
    df = df.loc[df["total_sales"] > 0].copy()
    if rank_choice == "Bottom 10":
        return df.sort_values([key, "reseller"], ascending=[True, True]).head(10)
    return df.sort_values([key, "reseller"], ascending=[False, True]).head(10)


def _render_kpis(year_filter, market_filter, category_filter) -> None:
    kpis = get_kpis(year=year_filter, market=market_filter, category=category_filter)
    growth = get_kpis_growth(year=year_filter, market=market_filter, category=category_filter)

    cols = st.columns(5)
    cols[0].metric("Total Revenue", _format_currency(kpis["total_revenue"]), f"{growth['revenue_growth']:.2f}%")
    cols[1].metric("Total Profit", _format_currency(kpis["total_profit"]), f"{growth['profit_growth']:.2f}%")
    cols[2].metric("Total Orders", f"{kpis['total_orders']:,.0f}", f"{growth['orders_growth']:.2f}%")
    cols[3].metric("Profit Margin", f"{kpis['profit_margin']:.2f}%", f"{growth['profit_margin_growth']:.2f}%")
    cols[4].metric("AOV", f"${kpis['aov']:.2f}", f"{growth['aov_growth']:.2f}%")


def _render_table(title: str, df: pd.DataFrame) -> None:
    st.markdown(f"##### {title}")
    st.dataframe(df, use_container_width=True, height=320)


def _render_overview_dashboard(year_filter, market_filter, category_filter) -> None:
    st.subheader("Dashboard chung")
    _render_kpis(year_filter, market_filter, category_filter)

    st.markdown("---")
    row1_col1, row1_col2, row1_col3 = st.columns(3)
    with row1_col1:
        st.subheader("1. Trend by Business Type")
        trend_metric = st.radio(
            "View mode",
            ["Revenue", "Profit"],
            horizontal=True,
            key="reseller_trend_metric",
            label_visibility="collapsed",
        )
        trend_fig = _plot_trend(year_filter, market_filter, category_filter, trend_metric)
        if trend_fig is None:
            st.info("No data available for the selected filters.")
        else:
            st.plotly_chart(trend_fig, use_container_width=True)
    with row1_col2:
        st.subheader("2. Total Sales Allocation by Business Type")
        donut_fig = _plot_donut(year_filter, market_filter, category_filter)
        if donut_fig is None:
            st.info("No data available for the selected filters.")
        else:
            st.plotly_chart(donut_fig, use_container_width=True)
    with row1_col3:
        st.subheader("3. Sales and Profit by Product Category")
        category_drill = st.radio(
            "Drill down",
            ["Category", "Subcategory"],
            horizontal=True,
            key="reseller_category_drill",
            label_visibility="collapsed",
        )
        category_fig = _plot_category_cluster(year_filter, market_filter, category_filter, category_drill)
        if category_fig is None:
            st.info("No data available for the selected filters.")
        else:
            st.plotly_chart(category_fig, use_container_width=True)

    st.markdown("---")
    row2_left, row2_right = st.columns(2)
    with row2_left:
        st.subheader("4. Sales by Region and Business Type")
        stack_fig = _plot_region_stack(year_filter, market_filter, category_filter)
        if stack_fig is None:
            st.info("No data available for the selected filters.")
        else:
            st.plotly_chart(stack_fig, use_container_width=True)
    with row2_right:
        st.subheader("5. Category → Subcategory Treemap")
        treemap_fig = _plot_category_treemap(year_filter, market_filter, category_filter)
        if treemap_fig is None:
            st.info("No data available for the selected filters.")
        else:
            st.plotly_chart(treemap_fig, use_container_width=True)

    st.markdown("---")
    st.subheader("6. Sales Flow From Business Type to Product Category")
    sankey_level = st.radio(
        "Flow level",
        ["Business Type → Category", "Business Type → Subcategory", "Business Type → Category → Subcategory"],
        horizontal=True,
        key="reseller_sankey_level",
        label_visibility="collapsed",
    )
    sankey_fig = _plot_sankey(year_filter, market_filter, category_filter, sankey_level)
    if sankey_fig is None:
        st.info("No data available for the selected filters.")
    else:
        st.plotly_chart(sankey_fig, use_container_width=True)

    st.markdown("---")
    row4_left, row4_right = st.columns(2)
    with row4_left:
        st.subheader("7. Reseller Ranking by Total Sales")
        sales_rank_choice = st.radio(
            "View mode",
            ["Top 10", "Bottom 10"],
            horizontal=True,
            key="reseller_sales_rank_choice",
            label_visibility="collapsed",
        )
        sales_df = _top_bottom_data("sales", sales_rank_choice, year_filter, market_filter, category_filter)
        sales_fig = _ranking_figure(sales_df, "total_sales", "reseller", "#22c55e")
        if sales_fig is None:
            st.info("No data available for the selected filters.")
        else:
            st.plotly_chart(sales_fig, use_container_width=True)
    with row4_right:
        st.subheader("8. Reseller Ranking by Profit Margin")
        margin_rank_choice = st.radio(
            "View mode",
            ["Top 10", "Bottom 10"],
            horizontal=True,
            key="reseller_margin_rank_choice",
            label_visibility="collapsed",
        )
        margin_df = _top_bottom_data("margin", margin_rank_choice, year_filter, market_filter, category_filter)
        margin_colors = ["#ef4444" if value < 0 else "#22c55e" for value in margin_df["profit_margin_pct"]]
        margin_fig = _ranking_figure(margin_df, "profit_margin_pct", "reseller", margin_colors)
        if margin_fig is None:
            st.info("No data available for the selected filters.")
        else:
            st.plotly_chart(margin_fig, use_container_width=True)


def _render_detail_view(
    view_mode: str,
    year_filter: str | None,
    market_filter: str | None,
    category_filter: str | None,
) -> None:
    chart_title = view_mode
    st.subheader(chart_title)

    if view_mode == "Trend by Business Type":
        trend_metric = st.radio(
            "View mode",
            ["Revenue", "Profit"],
            horizontal=True,
            key="detail_reseller_trend_metric",
            label_visibility="collapsed",
        )
        df = get_reseller_business_type_trend(year=year_filter, market=market_filter, category=category_filter)
        fig = _plot_trend(year_filter, market_filter, category_filter, trend_metric)
        if fig is None:
            st.info("No data available for the selected filters.")
        else:
            st.plotly_chart(fig, use_container_width=True)
        table_df = df[["year", "business_type", "total_sales", "profit"]] if not df.empty else df
        _render_table(f"Bảng data - {chart_title}", table_df)
        return

    if view_mode == "Total Sales Allocation":
        df = get_reseller_business_type_mix(year=year_filter, market=market_filter, category=category_filter)
        fig = _plot_donut(year_filter, market_filter, category_filter)
        if fig is None:
            st.info("No data available for the selected filters.")
        else:
            st.plotly_chart(fig, use_container_width=True)
        _render_table(f"Bảng data - {chart_title}", df)
        return

    if view_mode == "Sales and Profit by Category":
        category_drill = st.radio(
            "Drill down",
            ["Category", "Subcategory"],
            horizontal=True,
            key="detail_reseller_category_drill",
            label_visibility="collapsed",
        )
        df = (
            get_reseller_subcategory_performance(year=year_filter, market=market_filter, category=category_filter)
            if category_drill == "Subcategory"
            else get_reseller_category_profit(year=year_filter, market=market_filter, category=category_filter)
        )
        fig = _plot_category_cluster(year_filter, market_filter, category_filter, category_drill)
        if fig is None:
            st.info("No data available for the selected filters.")
        else:
            st.plotly_chart(fig, use_container_width=True)
        _render_table(f"Bảng data - {chart_title}", df)
        return

    if view_mode == "Sales by Region":
        df = get_reseller_region_business_mix_by_region(year=year_filter, market=market_filter, category=category_filter)
        fig = _plot_region_stack(year_filter, market_filter, category_filter)
        if fig is None:
            st.info("No data available for the selected filters.")
        else:
            st.plotly_chart(fig, use_container_width=True)
        _render_table(f"Bảng data - {chart_title}", df)
        return

    if view_mode == "Category Treemap":
        df = get_reseller_subcategory_performance(year=year_filter, market=market_filter, category=category_filter)
        fig = _plot_category_treemap(year_filter, market_filter, category_filter)
        if fig is None:
            st.info("No data available for the selected filters.")
        else:
            st.plotly_chart(fig, use_container_width=True)
        _render_table(f"Bảng data - {chart_title}", df)
        return

    if view_mode == "Sales Flow Sankey":
        flow_level = st.radio(
            "Flow level",
            ["Business Type → Category", "Business Type → Subcategory", "Business Type → Category → Subcategory"],
            horizontal=True,
            key="detail_reseller_sankey_level",
            label_visibility="collapsed",
        )
        if flow_level == "Business Type → Subcategory":
            df = get_reseller_sankey_business_to_subcategory(year=year_filter, market=market_filter, category=category_filter)
        elif flow_level == "Business Type → Category → Subcategory":
            df = get_reseller_sankey_business_category_subcategory(year=year_filter, market=market_filter, category=category_filter)
        elif flow_level == "Category → Subcategory":
            df = get_reseller_sankey_subcategory(year=year_filter, market=market_filter, category=category_filter)
        else:
            df = get_reseller_sankey(year=year_filter, market=market_filter, category=category_filter)
        fig = _plot_sankey(year_filter, market_filter, category_filter, flow_level)
        if fig is None:
            st.info("No data available for the selected filters.")
        else:
            st.plotly_chart(fig, use_container_width=True)
        _render_table(f"Bảng data - {chart_title}", df)
        return

    if view_mode == "Reseller Ranking by Total Sales":
        sales_rank_choice = st.radio("View mode", ["Top 10", "Bottom 10"], horizontal=True, key="detail_reseller_sales_rank_choice", label_visibility="collapsed")
        df = _top_bottom_data("sales", sales_rank_choice, year_filter, market_filter, category_filter)
        fig = _ranking_figure(df, "total_sales", "reseller", "#22c55e")
        if fig is None:
            st.info("No data available for the selected filters.")
        else:
            st.plotly_chart(fig, use_container_width=True)
        _render_table(f"Bảng data - {chart_title}", df)
        return

    if view_mode == "Reseller Ranking by Profit Margin":
        margin_rank_choice = st.radio("View mode", ["Top 10", "Bottom 10"], horizontal=True, key="detail_reseller_margin_rank_choice", label_visibility="collapsed")
        df = _top_bottom_data("margin", margin_rank_choice, year_filter, market_filter, category_filter)
        margin_colors = ["#ef4444" if value < 0 else "#22c55e" for value in df["profit_margin_pct"]]
        fig = _ranking_figure(df, "profit_margin_pct", "reseller", margin_colors)
        if fig is None:
            st.info("No data available for the selected filters.")
        else:
            st.plotly_chart(fig, use_container_width=True)
        _render_table(f"Bảng data - {chart_title}", df)
        return

    st.info("Chọn một chế độ xem hợp lệ từ sidebar.")


def main() -> None:
    st.set_page_config(page_title="Reseller Analysis", page_icon="🚚", layout="wide")
    _render_styles()

    st.title("Reseller Analysis")
    st.caption("Chọn dashboard tổng quan hoặc xem riêng từng biểu đồ và bảng data tương ứng.")

    view_mode, year, market, category = _get_dashboard_filters()

    if view_mode.startswith("📊 Dashboard"):
        _render_overview_dashboard(year, market, category)
    else:
        _render_detail_view(view_mode, year, market, category)


main()
