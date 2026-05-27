"""
revenue_charts.py

Mục đích:
- Chứa các hàm tạo biểu đồ Revenue dùng lại trong dashboard.

Việc cần làm:
- Biểu đồ revenue theo tháng.
- Biểu đồ revenue theo region.
- Biểu đồ top product theo revenue.
- Biểu đồ top salesperson theo revenue.

Lưu ý:
- File hiện chỉ có ghi chú, chưa có logic xử lý.
- Khi bắt đầu code, giữ tên hàm rõ ràng, có docstring ngắn, và không hard-code đường dẫn tùy tiện.
- Nếu thay đổi output của hàm, báo cho người phụ trách dashboard để tránh lỗi tích hợp.
"""
from typing import Optional
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


def _legend_below_title() -> dict:
    """Return a consistent legend layout placed below the title, outside plot area."""
    return dict(
        orientation="h",
        yanchor="bottom",
        y=1.05,
        xanchor="left",
        x=0,
        font=dict(size=11),
        bgcolor="rgba(0,0,0,0)",
        bordercolor="rgba(0,0,0,0)",
    )


def combo_revenue_profit(df: pd.DataFrame, date_col: str = "period") -> go.Figure:
    """Combo chart: bars for revenue and profit, line for profit margin (%)"""
    fig = go.Figure()
    fig.add_trace(go.Bar(x=df[date_col], y=df["revenue"], name="Revenue", marker_color="#0f766e"))
    fig.add_trace(go.Bar(x=df[date_col], y=df["profit"], name="Profit", marker_color="#34d399"))
    fig.add_trace(
        go.Scatter(
            x=df[date_col],
            y=df["profit_margin"],
            name="Profit Margin (%)",
            yaxis="y2",
            mode="lines+markers",
            line=dict(color="#06b6d4", width=2),
        )
    )

    fig.update_layout(
        yaxis=dict(title="Amount"),
        yaxis2=dict(title="Profit Margin (%)", overlaying="y", side="right", showgrid=False),
        barmode="group",
        legend=_legend_below_title(),
        margin=dict(t=60, b=80),
    )
    return fig


def donut_revenue_by_region(df: pd.DataFrame) -> go.Figure:
    """Donut chart of revenue by region with percent labels."""
    fig = px.pie(df, names="region", values="revenue", hole=0.5)
    fig.update_traces(textposition="inside", textinfo="percent")
    fig.update_traces(domain=dict(y=[0.0, 0.85]))
    fig.update_layout(legend=_legend_below_title(), margin=dict(t=60, b=80))
    return fig


def revenue_trend_by_category(df: pd.DataFrame) -> go.Figure:
    """Multi-line revenue trend by category across years."""
    fig = px.line(df, x="year", y="revenue", color="category", markers=True)
    fig.update_layout(xaxis_title="Year", yaxis_title="Revenue", legend=_legend_below_title(), margin=dict(t=60, b=80))
    return fig


def aov_line(df: pd.DataFrame, date_col: str = "period") -> go.Figure:
    fig = px.line(df, x=date_col, y="aov", markers=True, title="AOV Over Time")
    fig.update_layout(yaxis_title="AOV", legend=_legend_below_title(), margin=dict(t=60, b=80))
    return fig


def orders_and_aov_combo(df: pd.DataFrame, date_col: str = "period") -> go.Figure:
    fig = go.Figure()
    fig.add_trace(go.Bar(x=df[date_col], y=df["orders"], name="Total Orders", marker_color="#0f766e"))
    fig.add_trace(
        go.Scatter(x=df[date_col], y=df["aov"], name="AOV", yaxis="y2", mode="lines+markers", line=dict(color="#06b6d4"))
    )
    fig.update_layout(yaxis=dict(title="Orders"), yaxis2=dict(title="AOV", overlaying="y", side="right"), legend=_legend_below_title(), margin=dict(t=60, b=80))
    return fig


def revenue_growth_bar(df: pd.DataFrame) -> go.Figure:
    """Horizontal bar chart for growth percentage by region."""
    fig = px.bar(df, x="growth_pct", y="region", orientation="h", color="growth_pct", color_continuous_scale="Teal")
    fig.update_layout(
        xaxis_title="Growth (%)", 
        yaxis_title="Region", 
        margin=dict(t=60, b=60),
        # Cấu hình thanh dải màu nằm ngang, dưới title
        coloraxis_colorbar=dict(
            orientation="h",
            yanchor="bottom",
            y=1.05,
            xanchor="left",
            # THAY ĐỔI Ở ĐÂY: Dùng số âm để đẩy thanh màu qua trái
            x=-0.6, # Bạn có thể tăng giảm số này (ví dụ -0.1, -0.2) để canh chỉnh vừa mắt nhất
            title="",
            thickness=15,
            len=0.8
        )
    )
    return fig


def revenue_by_market_category_100pct(df: pd.DataFrame) -> go.Figure:
    """100% stacked horizontal bar chart: df must have columns region, category, revenue."""
    # Pivot to get category shares per region
    pivot = df.pivot_table(index="region", columns="category", values="revenue", aggfunc="sum").fillna(0)
    # compute percentages
    pct = pivot.div(pivot.sum(axis=1), axis=0)

    fig = go.Figure()
    for col in pct.columns:
        fig.add_trace(go.Bar(y=pct.index, x=pct[col], name=str(col), orientation="h"))

    fig.update_layout(barmode="stack", xaxis_tickformat=".0%", xaxis_title="Share", legend=_legend_below_title(), margin=dict(t=60, b=80))
    return fig