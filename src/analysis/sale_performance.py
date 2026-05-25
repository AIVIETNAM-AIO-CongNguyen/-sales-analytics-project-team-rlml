# Import pandas để đọc kết quả SQL thành DataFrame.
import pandas as pd


#nơi viết hàm xử lý 
from pathlib import Path
import sqlite3


def _get_db_path() -> Path:
    project_root = Path(__file__).resolve().parents[2]
    return project_root / "data" / "processed" / "sales_analysis.db"


def query_sql(sql: str) -> pd.DataFrame:
    """Run a SQL query against the processed SQLite DB and return a DataFrame."""
    db_path = _get_db_path()
    conn = sqlite3.connect(db_path)
    df = pd.read_sql_query(sql, conn)
    conn.close()
    return df


def query_sql_params(sql: str, params: tuple | None = None) -> pd.DataFrame:
    """Run a parameterized SQL query against the processed SQLite DB."""
    db_path = _get_db_path()
    conn = sqlite3.connect(db_path)
    df = pd.read_sql_query(sql, conn, params=params or ())
    conn.close()
    return df


def get_filter_options() -> dict:
    """Return available year, market and category options from the database."""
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

    years = years_df["year"].dropna().astype(str).tolist()
    markets = markets_df["market"].dropna().astype(str).tolist()
    categories = categories_df["category"].dropna().astype(str).tolist()

    return {
        "years": years,
        "markets": markets,
        "categories": categories,
    }


def _build_filters(year: str | None = None, market: str | None = None, category: str | None = None) -> tuple[str, tuple]:
    """Build WHERE clause and params for shared dashboard filters."""
    conditions = ["1=1"]
    params: list = []

    if year and year != "All":
        conditions.append("strftime('%Y', s.OrderDate) = ?")
        params.append(str(year))
    if market and market != "All":
        conditions.append("r.Region = ?")
        params.append(market)
    if category and category != "All":
        conditions.append("p.Category = ?")
        params.append(category)

    where_clause = " AND ".join(conditions)
    return where_clause, tuple(params)


def get_kpis(year: str | None = None, market: str | None = None, category: str | None = None) -> dict:
    """Return KPI numbers: total revenue, total profit, total orders, profit margin, AOV."""
    where_clause, params = _build_filters(year=year, market=market, category=category)
    sql = """
    SELECT
      SUM(Sales) as total_revenue,
      SUM(Sales - Cost) as total_profit,
            COUNT(DISTINCT SalesOrderNumber) as total_orders,
      AVG(Sales/NULLIF(Quantity,0)) as aov
    FROM Sales s
    LEFT JOIN Region r ON s.SalesTerritoryKey = r.SalesTerritoryKey
    LEFT JOIN Product p ON s.ProductKey = p.ProductKey
    WHERE {where_clause};
    """
    df = query_sql_params(sql.format(where_clause=where_clause), params)
    row = df.iloc[0]
    total_revenue = float(row["total_revenue"]) if row["total_revenue"] is not None else 0.0
    total_profit = float(row["total_profit"]) if row["total_profit"] is not None else 0.0
    total_orders = int(row["total_orders"]) if row["total_orders"] is not None else 0
    aov = float(row["aov"]) if row["aov"] is not None else 0.0
    profit_margin = (total_profit / total_revenue) * 100 if total_revenue else 0.0

    return {
        "total_revenue": total_revenue,
        "total_profit": total_profit,
        "total_orders": total_orders,
        "aov": aov,
        "profit_margin": profit_margin,
    }


def revenue_profit_over_time(freq: str = 'M', year: str | None = None, market: str | None = None, category: str | None = None) -> pd.DataFrame:
    """Return time series of revenue, profit and profit margin aggregated by month or year.

    freq: 'D'|'M'|'Y' -> day/month/year
    """
    # Use OrderDate from Sales table
    where_clause, params = _build_filters(year=year, market=market, category=category)
    df = query_sql_params(
        f"""
        SELECT s.OrderDate, s.Sales, s.Cost, s.SalesOrderNumber
        FROM Sales s
        LEFT JOIN Region r ON s.SalesTerritoryKey = r.SalesTerritoryKey
        LEFT JOIN Product p ON s.ProductKey = p.ProductKey
        WHERE s.OrderDate IS NOT NULL AND {where_clause}
        """,
        params,
    )
    df["OrderDate"] = pd.to_datetime(df["OrderDate"], errors="coerce")
    if freq.upper() == "Y":
        df["period"] = df["OrderDate"].dt.to_period("Y").dt.start_time
    elif freq.upper() == "Q":
        df["period"] = df["OrderDate"].dt.to_period("Q").dt.start_time
    elif freq.upper() == "D":
        df["period"] = df["OrderDate"].dt.to_period("D").dt.start_time
    else:
        df["period"] = df["OrderDate"].dt.to_period("M").dt.start_time

    agg = df.groupby("period").agg(revenue=("Sales", "sum"), cost=("Cost", "sum"), orders=("SalesOrderNumber", "nunique"))
    agg = agg.reset_index()
    agg["profit"] = agg["revenue"] - agg["cost"]
    agg["profit_margin"] = (agg["profit"] / agg["revenue"]).fillna(0) * 100
    return agg


def revenue_by_region(year: str | None = None, market: str | None = None, category: str | None = None) -> pd.DataFrame:
    """Return total revenue by region."""
    where_clause, params = _build_filters(year=year, market=market, category=category)
    sql = """
    SELECT r.Region as region, SUM(s.Sales) as revenue
    FROM Sales s
    LEFT JOIN Region r ON s.SalesTerritoryKey = r.SalesTerritoryKey
    LEFT JOIN Product p ON s.ProductKey = p.ProductKey
    WHERE {where_clause}
    GROUP BY r.Region
    ORDER BY revenue DESC;
    """
    return query_sql_params(sql.format(where_clause=where_clause), params)


def revenue_trend_by_category(year: str | None = None, market: str | None = None, category: str | None = None) -> pd.DataFrame:
    """Return revenue by year and category.
    Assumes Sales table can be joined to Product to get Category.
    """
    where_clause, params = _build_filters(year=year, market=market, category=category)
    sql = """
    SELECT strftime('%Y', OrderDate) as year, p.Category as category, SUM(s.Sales) as revenue
    FROM Sales s
    LEFT JOIN Product p ON s.ProductKey = p.ProductKey
    LEFT JOIN Region r ON s.SalesTerritoryKey = r.SalesTerritoryKey
    WHERE OrderDate IS NOT NULL AND {where_clause}
    GROUP BY year, category
    ORDER BY year, category;
    """
    df = query_sql_params(sql.format(where_clause=where_clause), params)
    df["year"] = df["year"].astype(str)
    return df


def aov_over_time(freq: str = 'M', year: str | None = None, market: str | None = None, category: str | None = None) -> pd.DataFrame:
    """Average order value over time."""
    df = revenue_profit_over_time(freq=freq, year=year, market=market, category=category)
    df["aov"] = df.apply(lambda r: r["revenue"] / r["orders"] if r["orders"] else 0, axis=1)
    return df[["period", "aov"]]


def orders_and_aov_over_time(freq: str = 'M', year: str | None = None, market: str | None = None, category: str | None = None) -> pd.DataFrame:
    df = revenue_profit_over_time(freq=freq, year=year, market=market, category=category)
    df["aov"] = df.apply(lambda r: r["revenue"] / r["orders"] if r["orders"] else 0, axis=1)
    return df[["period", "orders", "aov"]]


def revenue_growth_by_region(year: str | None = None, market: str | None = None, category: str | None = None) -> pd.DataFrame:
    """Compute YoY revenue growth per region (latest year vs previous year) in percent."""
    where_clause, params = _build_filters(year=year, market=market, category=category)
    sql = """
    SELECT r.Region as region, strftime('%Y', s.OrderDate) as year, SUM(s.Sales) as revenue
    FROM Sales s
    LEFT JOIN Region r ON s.SalesTerritoryKey = r.SalesTerritoryKey
    LEFT JOIN Product p ON s.ProductKey = p.ProductKey
    WHERE s.OrderDate IS NOT NULL AND {where_clause}
    GROUP BY region, year
    ORDER BY region, year;
    """
    df = query_sql_params(sql.format(where_clause=where_clause), params)
    df_pivot = df.pivot(index="region", columns="year", values="revenue").fillna(0)
    years = sorted(df_pivot.columns)
    if len(years) < 2:
        df_pivot["growth_pct"] = 0.0
    else:
        latest = years[-1]
        prev = years[-2]
        df_pivot["growth_pct"] = ((df_pivot[latest] - df_pivot[prev]) / df_pivot[prev].replace({0: pd.NA})) * 100
        df_pivot["growth_pct"] = df_pivot["growth_pct"].fillna(0)
    return df_pivot.reset_index()[["region", "growth_pct"]]


def revenue_by_market_and_category(year: str | None = None, market: str | None = None, category: str | None = None) -> pd.DataFrame:
    """Return revenue share by market and category (for 100% stacked bars)."""
    where_clause, params = _build_filters(year=year, market=market, category=category)
    sql = """
    SELECT r.Region as region, p.Category as category, SUM(s.Sales) as revenue
    FROM Sales s
    LEFT JOIN Region r ON s.SalesTerritoryKey = r.SalesTerritoryKey
    LEFT JOIN Product p ON s.ProductKey = p.ProductKey
    WHERE {where_clause}
    GROUP BY region, category
    ORDER BY region, category;
    """
    return query_sql_params(sql.format(where_clause=where_clause), params)


def get_kpis_growth(year: str | None = None, market: str | None = None, category: str | None = None) -> dict:
    """Calculate YoY growth % for KPIs (revenue, profit, orders, aov, profit margin)."""
    where_clause, params = _build_filters(year=year, market=market, category=category)
    sql = """
    SELECT strftime('%Y', s.OrderDate) as year,
           SUM(s.Sales) as total_revenue,
           SUM(s.Sales - s.Cost) as total_profit,
        COUNT(DISTINCT s.SalesOrderNumber) as total_orders,
           AVG(s.Sales/NULLIF(s.Quantity,0)) as aov
    FROM Sales s
    LEFT JOIN Region r ON s.SalesTerritoryKey = r.SalesTerritoryKey
    LEFT JOIN Product p ON s.ProductKey = p.ProductKey
    WHERE s.OrderDate IS NOT NULL AND {where_clause}
    GROUP BY year
    ORDER BY year;
    """
    df = query_sql_params(sql.format(where_clause=where_clause), params)
    if len(df) < 2:
        return {
            "revenue_growth": 0.0,
            "profit_growth": 0.0,
            "orders_growth": 0.0,
            "aov_growth": 0.0,
            "profit_margin_growth": 0.0,
        }

    prev_row = df.iloc[-2]
    curr_row = df.iloc[-1]
    prev_margin = (prev_row["total_profit"] / prev_row["total_revenue"] * 100) if prev_row["total_revenue"] else 0.0
    curr_margin = (curr_row["total_profit"] / curr_row["total_revenue"] * 100) if curr_row["total_revenue"] else 0.0

    revenue_growth = ((curr_row["total_revenue"] - prev_row["total_revenue"]) / prev_row["total_revenue"] * 100) if prev_row["total_revenue"] else 0.0
    profit_growth = ((curr_row["total_profit"] - prev_row["total_profit"]) / prev_row["total_profit"] * 100) if prev_row["total_profit"] else 0.0
    orders_growth = ((curr_row["total_orders"] - prev_row["total_orders"]) / prev_row["total_orders"] * 100) if prev_row["total_orders"] else 0.0
    aov_growth = ((curr_row["aov"] - prev_row["aov"]) / prev_row["aov"] * 100) if prev_row["aov"] else 0.0
    profit_margin_growth = ((curr_margin - prev_margin) / prev_margin * 100) if prev_margin else 0.0

    return {
        "revenue_growth": revenue_growth,
        "profit_growth": profit_growth,
        "orders_growth": orders_growth,
        "aov_growth": aov_growth,
        "profit_margin_growth": profit_margin_growth,
    }


def main():
    # quick test when executed directly
    print(get_kpis())


if __name__ == "__main__":
    main()