"""Shared aggregation helpers for Reseller and Salesperson dashboards."""

from __future__ import annotations

import pandas as pd

from src.analysis.sale_performance import query_sql, query_sql_params


def get_dashboard_filter_options() -> dict:
    """Return common filter options used by the analytical dashboards."""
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
    business_types_df = query_sql(
        """
        SELECT DISTINCT "Business Type" AS business_type
        FROM Reseller
        WHERE "Business Type" IS NOT NULL
        ORDER BY business_type;
        """
    )
    regions_df = query_sql(
        """
        SELECT DISTINCT Region AS region
        FROM Region
        WHERE Region IS NOT NULL
        ORDER BY region;
        """
    )
    titles_df = query_sql(
        """
        SELECT DISTINCT Title AS title
        FROM Salesperson
        WHERE Title IS NOT NULL
        ORDER BY title;
        """
    )

    return {
        "years": years_df["year"].dropna().astype(str).tolist(),
        "markets": markets_df["market"].dropna().astype(str).tolist(),
        "categories": categories_df["category"].dropna().astype(str).tolist(),
        "business_types": business_types_df["business_type"].dropna().astype(str).tolist(),
        "regions": regions_df["region"].dropna().astype(str).tolist(),
        "titles": titles_df["title"].dropna().astype(str).tolist(),
    }


def _sales_filters(year: str | None = None, market: str | None = None, category: str | None = None) -> tuple[str, tuple]:
    conditions = ["s.OrderDate IS NOT NULL"]
    params: list = []

    if year:
        conditions.append("strftime('%Y', s.OrderDate) = ?")
        params.append(str(year))
    if market:
        conditions.append("r.Region = ?")
        params.append(market)
    if category:
        conditions.append("p.Category = ?")
        params.append(category)

    return " AND ".join(conditions), tuple(params)


def _target_filters(year: str | None = None, market: str | None = None) -> tuple[str, tuple]:
    conditions = ["1=1"]
    params: list = []

    if year:
        conditions.append("strftime('%Y', t.TargetMonth) = ?")
        params.append(str(year))
    if market:
        conditions.append(
            """
            EXISTS (
                SELECT 1
                FROM SalespersonRegion sr
                INNER JOIN Region r ON r.SalesTerritoryKey = sr.SalesTerritoryKey
                WHERE sr.EmployeeKey = t.EmployeeID
                  AND r.Region = ?
            )
            """.strip()
        )
        params.append(market)

    return " AND ".join(conditions), tuple(params)


def _to_period_start(series: pd.Series, freq: str = "M") -> pd.Series:
    dt = pd.to_datetime(series, errors="coerce")
    freq = freq.upper()
    if freq == "Q":
        return dt.dt.to_period("Q").dt.start_time
    if freq == "Y":
        return dt.dt.to_period("Y").dt.start_time
    return dt.dt.to_period("M").dt.start_time


def get_reseller_kpis(year: str | None = None, market: str | None = None, category: str | None = None) -> dict:
    where_clause, params = _sales_filters(year=year, market=market, category=category)
    df = query_sql_params(
        f"""
        SELECT
            SUM(s.Sales) AS total_sales,
            SUM(s.Cost) AS total_cost,
            COUNT(DISTINCT s.SalesOrderNumber) AS total_orders
        FROM Sales s
        LEFT JOIN Reseller re ON s.ResellerKey = re.ResellerKey
        LEFT JOIN Region r ON s.SalesTerritoryKey = r.SalesTerritoryKey
        LEFT JOIN Product p ON s.ProductKey = p.ProductKey
        WHERE {where_clause}
        """,
        params,
    )
    row = df.iloc[0]
    total_sales = float(row["total_sales"] or 0.0)
    total_cost = float(row["total_cost"] or 0.0)
    profit = total_sales - total_cost
    profit_margin_pct = (profit / total_sales * 100) if total_sales else 0.0

    return {
        "total_sales": total_sales,
        "total_profit": profit,
        "profit_margin_pct": profit_margin_pct,
        "total_orders": int(row["total_orders"] or 0),
        # Backward-compatible aliases used by older pages.
        "gross_profit": profit,
        "gross_margin_pct": profit_margin_pct,
    }


def get_reseller_trend(year: str | None = None, market: str | None = None, category: str | None = None, freq: str = "M") -> pd.DataFrame:
    where_clause, params = _sales_filters(year=year, market=market, category=category)
    df = query_sql_params(
        f"""
        SELECT s.OrderDate, s.Sales, s.Cost
        FROM Sales s
        LEFT JOIN Reseller re ON s.ResellerKey = re.ResellerKey
        LEFT JOIN Region r ON s.SalesTerritoryKey = r.SalesTerritoryKey
        LEFT JOIN Product p ON s.ProductKey = p.ProductKey
        WHERE {where_clause}
        """,
        params,
    )
    if df.empty:
        return df

    df = df.copy()
    df["period"] = _to_period_start(df["OrderDate"], freq=freq)
    grouped = (
        df.groupby("period")
        .agg(total_sales=("Sales", "sum"), total_cost=("Cost", "sum"))
        .reset_index()
        .sort_values("period")
    )
    grouped["profit"] = grouped["total_sales"] - grouped["total_cost"]
    grouped["profit_margin_pct"] = grouped.apply(
        lambda row: (row["profit"] / row["total_sales"] * 100) if row["total_sales"] else 0.0,
        axis=1,
    )
    return grouped


def get_reseller_business_type_trend(year: str | None = None, market: str | None = None, category: str | None = None) -> pd.DataFrame:
    where_clause, params = _sales_filters(year=year, market=market, category=category)
    df = query_sql_params(
        f"""
        SELECT
            strftime('%Y', s.OrderDate) AS year,
            COALESCE(re."Business Type", 'Unknown') AS business_type,
            SUM(s.Sales) AS total_sales,
            SUM(s.Cost) AS total_cost
        FROM Sales s
        LEFT JOIN Reseller re ON s.ResellerKey = re.ResellerKey
        LEFT JOIN Region r ON s.SalesTerritoryKey = r.SalesTerritoryKey
        LEFT JOIN Product p ON s.ProductKey = p.ProductKey
        WHERE {where_clause}
        GROUP BY year, business_type
        ORDER BY year, business_type
        """,
        params,
    )
    if df.empty:
        return df

    df = df.copy()
    df["profit"] = df["total_sales"] - df["total_cost"]
    return df[["year", "business_type", "total_sales", "profit"]]


def get_reseller_business_type_mix(year: str | None = None, market: str | None = None, category: str | None = None) -> pd.DataFrame:
    where_clause, params = _sales_filters(year=year, market=market, category=category)
    return query_sql_params(
        f"""
        SELECT
            COALESCE(re."Business Type", 'Unknown') AS business_type,
            SUM(s.Sales) AS total_sales
        FROM Sales s
        LEFT JOIN Reseller re ON s.ResellerKey = re.ResellerKey
        LEFT JOIN Region r ON s.SalesTerritoryKey = r.SalesTerritoryKey
        LEFT JOIN Product p ON s.ProductKey = p.ProductKey
        WHERE {where_clause}
        GROUP BY business_type
        ORDER BY total_sales DESC
        """,
        params,
    )


def get_reseller_region_business_mix(year: str | None = None, market: str | None = None, category: str | None = None) -> pd.DataFrame:
    where_clause, params = _sales_filters(year=year, market=market, category=category)
    return query_sql_params(
        f"""
        SELECT
            COALESCE(r."Group", 'Unknown') AS region_group,
            COALESCE(re."Business Type", 'Unknown') AS business_type,
            SUM(s.Sales) AS total_sales
        FROM Sales s
        LEFT JOIN Reseller re ON s.ResellerKey = re.ResellerKey
        LEFT JOIN Region r ON s.SalesTerritoryKey = r.SalesTerritoryKey
        LEFT JOIN Product p ON s.ProductKey = p.ProductKey
        WHERE {where_clause}
        GROUP BY region_group, business_type
        ORDER BY region_group, business_type
        """,
        params,
    )


def get_reseller_region_business_mix_by_region(year: str | None = None, market: str | None = None, category: str | None = None) -> pd.DataFrame:
    where_clause, params = _sales_filters(year=year, market=market, category=category)
    return query_sql_params(
        f"""
        SELECT
            COALESCE(r.Region, 'Unknown') AS region,
            COALESCE(re."Business Type", 'Unknown') AS business_type,
            SUM(s.Sales) AS total_sales
        FROM Sales s
        LEFT JOIN Reseller re ON s.ResellerKey = re.ResellerKey
        LEFT JOIN Region r ON s.SalesTerritoryKey = r.SalesTerritoryKey
        LEFT JOIN Product p ON s.ProductKey = p.ProductKey
        WHERE {where_clause}
        GROUP BY region, business_type
        ORDER BY region, business_type
        """,
        params,
    )


def get_reseller_margin_heatmap(year: str | None = None, market: str | None = None, category: str | None = None) -> pd.DataFrame:
    where_clause, params = _sales_filters(year=year, market=market, category=category)
    df = query_sql_params(
        f"""
        SELECT
            COALESCE(re."Business Type", 'Unknown') AS business_type,
            COALESCE(p.Category, 'Unknown') AS category,
            SUM(s.Sales) AS total_sales,
            SUM(s.Cost) AS total_cost
        FROM Sales s
        LEFT JOIN Reseller re ON s.ResellerKey = re.ResellerKey
        LEFT JOIN Region r ON s.SalesTerritoryKey = r.SalesTerritoryKey
        LEFT JOIN Product p ON s.ProductKey = p.ProductKey
        WHERE {where_clause}
        GROUP BY business_type, category
        ORDER BY business_type, category
        """,
        params,
    )
    if df.empty:
        return df

    df = df.copy()
    df["profit"] = df["total_sales"].fillna(0) - df["total_cost"].fillna(0)
    df["profit_margin_pct"] = df.apply(
        lambda row: (row["profit"] / row["total_sales"] * 100) if row["total_sales"] else 0.0,
        axis=1,
    )
    return df[["business_type", "category", "profit_margin_pct"]]


def get_reseller_category_profit(year: str | None = None, market: str | None = None, category: str | None = None) -> pd.DataFrame:
    where_clause, params = _sales_filters(year=year, market=market, category=category)
    df = query_sql_params(
        f"""
        SELECT
            COALESCE(p.Category, 'Unknown') AS category,
            SUM(s.Sales) AS total_sales,
            SUM(s.Cost) AS total_cost
        FROM Sales s
        LEFT JOIN Reseller re ON s.ResellerKey = re.ResellerKey
        LEFT JOIN Region r ON s.SalesTerritoryKey = r.SalesTerritoryKey
        LEFT JOIN Product p ON s.ProductKey = p.ProductKey
        WHERE {where_clause}
        GROUP BY category
        ORDER BY category
        """,
        params,
    )
    if df.empty:
        return df

    df = df.copy()
    df["profit"] = df["total_sales"] - df["total_cost"]
    return df[["category", "total_sales", "profit"]]


def get_reseller_subcategory_performance(year: str | None = None, market: str | None = None, category: str | None = None) -> pd.DataFrame:
    where_clause, params = _sales_filters(year=year, market=market, category=category)
    df = query_sql_params(
        f"""
        SELECT
            COALESCE(p.Subcategory, 'Unknown') AS subcategory,
            COALESCE(p.Category, 'Unknown') AS category,
            SUM(s.Sales) AS total_sales,
            SUM(s.Cost) AS total_cost
        FROM Sales s
        LEFT JOIN Reseller re ON s.ResellerKey = re.ResellerKey
        LEFT JOIN Region r ON s.SalesTerritoryKey = r.SalesTerritoryKey
        LEFT JOIN Product p ON s.ProductKey = p.ProductKey
        WHERE {where_clause}
        GROUP BY subcategory, category
        ORDER BY total_sales DESC, subcategory
        """,
        params,
    )
    if df.empty:
        return df

    df = df.copy()
    df["profit"] = df["total_sales"] - df["total_cost"]
    df["profit_margin_pct"] = df.apply(
        lambda row: (row["profit"] / row["total_sales"] * 100) if row["total_sales"] else 0.0,
        axis=1,
    )
    return df[["subcategory", "category", "total_sales", "profit", "profit_margin_pct"]]


def get_reseller_sankey(year: str | None = None, market: str | None = None, category: str | None = None) -> pd.DataFrame:
    where_clause, params = _sales_filters(year=year, market=market, category=category)
    return query_sql_params(
        f"""
        SELECT
            COALESCE(re."Business Type", 'Unknown') AS source,
            COALESCE(p.Category, 'Unknown') AS target,
            SUM(s.Sales) AS total_sales
        FROM Sales s
        LEFT JOIN Reseller re ON s.ResellerKey = re.ResellerKey
        LEFT JOIN Region r ON s.SalesTerritoryKey = r.SalesTerritoryKey
        LEFT JOIN Product p ON s.ProductKey = p.ProductKey
        WHERE {where_clause}
        GROUP BY source, target
        ORDER BY source, target
        """,
        params,
    )


def get_reseller_sankey_subcategory(year: str | None = None, market: str | None = None, category: str | None = None) -> pd.DataFrame:
    where_clause, params = _sales_filters(year=year, market=market, category=category)
    return query_sql_params(
        f"""
        SELECT
            COALESCE(p.Category, 'Unknown') AS source,
            COALESCE(p.Subcategory, 'Unknown') AS target,
            SUM(s.Sales) AS total_sales
        FROM Sales s
        LEFT JOIN Reseller re ON s.ResellerKey = re.ResellerKey
        LEFT JOIN Region r ON s.SalesTerritoryKey = r.SalesTerritoryKey
        LEFT JOIN Product p ON s.ProductKey = p.ProductKey
        WHERE {where_clause}
        GROUP BY source, target
        ORDER BY source, target
        """,
        params,
    )


def get_reseller_sankey_business_to_subcategory(year: str | None = None, market: str | None = None, category: str | None = None) -> pd.DataFrame:
    where_clause, params = _sales_filters(year=year, market=market, category=category)
    return query_sql_params(
        f"""
        SELECT
            COALESCE(re."Business Type", 'Unknown') AS source,
            COALESCE(p.Subcategory, 'Unknown') AS target,
            SUM(s.Sales) AS total_sales
        FROM Sales s
        LEFT JOIN Reseller re ON s.ResellerKey = re.ResellerKey
        LEFT JOIN Region r ON s.SalesTerritoryKey = r.SalesTerritoryKey
        LEFT JOIN Product p ON s.ProductKey = p.ProductKey
        WHERE {where_clause}
        GROUP BY source, target
        ORDER BY source, target
        """,
        params,
    )


def get_reseller_sankey_business_category_subcategory(year: str | None = None, market: str | None = None, category: str | None = None) -> pd.DataFrame:
    where_clause, params = _sales_filters(year=year, market=market, category=category)
    base_df = query_sql_params(
        f"""
        SELECT
            COALESCE(re."Business Type", 'Unknown') AS business_type,
            COALESCE(p.Category, 'Unknown') AS category,
            COALESCE(p.Subcategory, 'Unknown') AS subcategory,
            SUM(s.Sales) AS total_sales
        FROM Sales s
        LEFT JOIN Reseller re ON s.ResellerKey = re.ResellerKey
        LEFT JOIN Region r ON s.SalesTerritoryKey = r.SalesTerritoryKey
        LEFT JOIN Product p ON s.ProductKey = p.ProductKey
        WHERE {where_clause}
        GROUP BY business_type, category, subcategory
        ORDER BY business_type, category, subcategory
        """,
        params,
    )
    if base_df.empty:
        return base_df

    business_category = base_df.groupby(["business_type", "category"], as_index=False)["total_sales"].sum()
    category_subcategory = base_df.groupby(["category", "subcategory"], as_index=False)["total_sales"].sum()

    business_category = business_category.rename(columns={"business_type": "source", "category": "target"})
    category_subcategory = category_subcategory.rename(columns={"category": "source", "subcategory": "target"})

    return pd.concat([business_category, category_subcategory], ignore_index=True)


def get_reseller_summary(year: str | None = None, market: str | None = None, category: str | None = None) -> pd.DataFrame:
    where_clause, params = _sales_filters(year=year, market=market, category=category)
    df = query_sql_params(
        f"""
        SELECT
            COALESCE(re.Reseller, 'Unknown') AS reseller,
            COALESCE(re."Business Type", 'Unknown') AS business_type,
            SUM(s.Sales) AS total_sales,
            SUM(s.Cost) AS total_cost,
            COUNT(DISTINCT s.SalesOrderNumber) AS total_orders
        FROM Sales s
        LEFT JOIN Reseller re ON s.ResellerKey = re.ResellerKey
        LEFT JOIN Region r ON s.SalesTerritoryKey = r.SalesTerritoryKey
        LEFT JOIN Product p ON s.ProductKey = p.ProductKey
        WHERE {where_clause}
        GROUP BY reseller, business_type
        ORDER BY total_sales DESC, reseller ASC
        """,
        params,
    )
    if df.empty:
        return df

    df = df.copy()
    df["profit"] = df["total_sales"].fillna(0) - df["total_cost"].fillna(0)
    df["profit_margin_pct"] = df.apply(
        lambda row: (row["profit"] / row["total_sales"] * 100) if row["total_sales"] else 0.0,
        axis=1,
    )
    return df[["reseller", "business_type", "total_sales", "profit", "profit_margin_pct", "total_orders"]]


def get_salesperson_kpis(year: str | None = None, market: str | None = None) -> dict:
    sales_where, sales_params = _sales_filters(year=year, market=market, category=None)
    actual_df = query_sql_params(
        f"""
        SELECT SUM(s.Sales) AS actual_sales
        FROM Sales s
        LEFT JOIN Salesperson sp ON s.EmployeeKey = sp.EmployeeKey
        LEFT JOIN Region r ON s.SalesTerritoryKey = r.SalesTerritoryKey
        LEFT JOIN Product p ON s.ProductKey = p.ProductKey
        WHERE {sales_where}
        """,
        sales_params,
    )

    target_where, target_params = _target_filters(year=year, market=market)
    target_df = query_sql_params(
        f"""
        SELECT SUM(t.Target) AS target_sales
        FROM Targets t
        WHERE {target_where}
        """,
        target_params,
    )

    actual_sales = float(actual_df.iloc[0]["actual_sales"] or 0.0)
    target_sales = float(target_df.iloc[0]["target_sales"] or 0.0)
    achievement_pct = (actual_sales / target_sales * 100) if target_sales else 0.0

    active_df = query_sql_params(
        f"""
        SELECT COUNT(DISTINCT s.EmployeeKey) AS active_salespersons
        FROM Sales s
        LEFT JOIN Salesperson sp ON s.EmployeeKey = sp.EmployeeKey
        LEFT JOIN Region r ON s.SalesTerritoryKey = r.SalesTerritoryKey
        LEFT JOIN Product p ON s.ProductKey = p.ProductKey
        WHERE {sales_where}
        """,
        sales_params,
    )

    return {
        "actual_sales": actual_sales,
        "target_sales": target_sales,
        "achievement_pct": achievement_pct,
        "active_salespersons": int(active_df.iloc[0]["active_salespersons"] or 0),
    }


def get_salesperson_trend(year: str | None = None, market: str | None = None) -> pd.DataFrame:
    sales_where, sales_params = _sales_filters(year=year, market=market, category=None)
    actual_df = query_sql_params(
        f"""
        SELECT s.OrderDate, s.Sales
        FROM Sales s
        LEFT JOIN Salesperson sp ON s.EmployeeKey = sp.EmployeeKey
        LEFT JOIN Region r ON s.SalesTerritoryKey = r.SalesTerritoryKey
        LEFT JOIN Product p ON s.ProductKey = p.ProductKey
        WHERE {sales_where}
        """,
        sales_params,
    )
    actual_df = actual_df.copy()
    actual_df["period"] = _to_period_start(actual_df["OrderDate"], freq="M")
    actual_month = actual_df.groupby("period", as_index=False).agg(actual_sales=("Sales", "sum"))

    target_where, target_params = _target_filters(year=year, market=market)
    target_df = query_sql_params(
        f"""
        SELECT t.TargetMonth, t.Target
        FROM Targets t
        WHERE {target_where}
        """,
        target_params,
    )
    target_df = target_df.copy()
    target_df["period"] = _to_period_start(target_df["TargetMonth"], freq="M")
    target_month = target_df.groupby("period", as_index=False).agg(target_sales=("Target", "sum"))

    merged = pd.merge(actual_month, target_month, on="period", how="outer").sort_values("period")
    merged["actual_sales"] = merged["actual_sales"].fillna(0)
    merged["target_sales"] = merged["target_sales"].fillna(0)
    return merged


def get_salesperson_region_compare(year: str | None = None, market: str | None = None) -> pd.DataFrame:
    sales_where, sales_params = _sales_filters(year=year, market=market, category=None)
    actual_df = query_sql_params(
        f"""
        SELECT
            COALESCE(r.Region, 'Unknown') AS region,
            SUM(s.Sales) AS actual_sales
        FROM Sales s
        LEFT JOIN Salesperson sp ON s.EmployeeKey = sp.EmployeeKey
        LEFT JOIN Region r ON s.SalesTerritoryKey = r.SalesTerritoryKey
        LEFT JOIN Product p ON s.ProductKey = p.ProductKey
        WHERE {sales_where}
        GROUP BY region
        ORDER BY region
        """,
        sales_params,
    )

    target_where, target_params = _target_filters(year=year, market=market)
    target_df = query_sql_params(
        f"""
        SELECT
            COALESCE(r.Region, 'Unknown') AS region,
            SUM(t.Target) AS target_sales
        FROM Targets t
        LEFT JOIN SalespersonRegion sr ON t.EmployeeID = sr.EmployeeKey
        LEFT JOIN Region r ON sr.SalesTerritoryKey = r.SalesTerritoryKey
        WHERE {target_where}
        GROUP BY region
        ORDER BY region
        """,
        target_params,
    )

    merged = pd.merge(actual_df, target_df, on="region", how="outer").sort_values("region")
    merged["actual_sales"] = merged["actual_sales"].fillna(0)
    merged["target_sales"] = merged["target_sales"].fillna(0)
    return merged


def get_salesperson_region_title_matrix(year: str | None = None, market: str | None = None) -> pd.DataFrame:
    sales_where, sales_params = _sales_filters(year=year, market=market, category=None)
    return query_sql_params(
        f"""
        SELECT
            COALESCE(r.Region, 'Unknown') AS region,
            COALESCE(sp.Title, 'Unknown') AS title,
            SUM(s.Sales) AS actual_sales
        FROM Sales s
        LEFT JOIN Salesperson sp ON s.EmployeeKey = sp.EmployeeKey
        LEFT JOIN Region r ON s.SalesTerritoryKey = r.SalesTerritoryKey
        LEFT JOIN Product p ON s.ProductKey = p.ProductKey
        WHERE {sales_where}
        GROUP BY region, title
        ORDER BY region, title
        """,
        sales_params,
    )


def get_salesperson_category_mix(year: str | None = None, market: str | None = None) -> pd.DataFrame:
    sales_where, sales_params = _sales_filters(year=year, market=market, category=None)
    return query_sql_params(
        f"""
        SELECT
            COALESCE(r.Region, 'Unknown') AS region,
            COALESCE(p.Category, 'Unknown') AS category,
            SUM(s.Sales) AS actual_sales
        FROM Sales s
        LEFT JOIN Salesperson sp ON s.EmployeeKey = sp.EmployeeKey
        LEFT JOIN Region r ON s.SalesTerritoryKey = r.SalesTerritoryKey
        LEFT JOIN Product p ON s.ProductKey = p.ProductKey
        WHERE {sales_where}
        GROUP BY region, category
        ORDER BY region, category
        """,
        sales_params,
    )

def get_salesperson_yearly_trend(year: str | None = None, market: str | None = None) -> pd.DataFrame:
    sales_where, sales_params = _sales_filters(year=year, market=market, category=None)
    actual_df = query_sql_params(
        f"""
        SELECT
            strftime('%Y', s.OrderDate) AS period,
            SUM(s.Sales) AS actual_sales
        FROM Sales s
        LEFT JOIN Salesperson sp ON s.EmployeeKey = sp.EmployeeKey
        LEFT JOIN Region r ON s.SalesTerritoryKey = r.SalesTerritoryKey
        LEFT JOIN Product p ON s.ProductKey = p.ProductKey
        WHERE {sales_where}
        GROUP BY period
        ORDER BY period
        """,
        sales_params,
    )

    target_where, target_params = _target_filters(year=year, market=market)
    target_df = query_sql_params(
        f"""
        SELECT
            strftime('%Y', t.TargetMonth) AS period,
            SUM(t.Target) AS target_sales
        FROM Targets t
        WHERE {target_where}
        GROUP BY period
        ORDER BY period
        """,
        target_params,
    )

    merged = pd.merge(actual_df, target_df, on="period", how="outer").sort_values("period")
    merged["actual_sales"] = merged["actual_sales"].fillna(0)
    merged["target_sales"] = merged["target_sales"].fillna(0)
    merged["achievement_pct"] = merged.apply(
        lambda row: (row["actual_sales"] / row["target_sales"] * 100) if row["target_sales"] else 0.0,
        axis=1,
    )
    return merged


def get_salesperson_region_actual_target(year: str | None = None, market: str | None = None) -> pd.DataFrame:
    sales_where, sales_params = _sales_filters(year=year, market=market, category=None)
    actual_df = query_sql_params(
        f"""
        SELECT
            r.Region AS region,
            SUM(s.Sales) AS actual_sales
        FROM Sales s
        LEFT JOIN Salesperson sp ON s.EmployeeKey = sp.EmployeeKey
        LEFT JOIN Region r ON s.SalesTerritoryKey = r.SalesTerritoryKey
        LEFT JOIN Product p ON s.ProductKey = p.ProductKey
        WHERE {sales_where}
          AND r.Region IS NOT NULL
        GROUP BY region
        ORDER BY region
        """,
        sales_params,
    )

    target_where, target_params = _target_filters(year=year, market=market)
    target_df = query_sql_params(
        f"""
        SELECT
            r.Region AS region,
            SUM(t.Target) AS target_sales
        FROM Targets t
        JOIN Salesperson sp
            ON t.EmployeeID = sp.EmployeeID
        JOIN SalespersonRegion sr
            ON sp.EmployeeKey = sr.EmployeeKey
        JOIN Region r
            ON sr.SalesTerritoryKey = r.SalesTerritoryKey
        WHERE {target_where}
          AND r.Region IS NOT NULL
        GROUP BY region
        ORDER BY region
        """,
        target_params,
    )

    merged = pd.merge(actual_df, target_df, on="region", how="outer").sort_values("region")
    merged["actual_sales"] = merged["actual_sales"].fillna(0)
    merged["target_sales"] = merged["target_sales"].fillna(0)
    return merged


def get_salesperson_actual_summary(year: str | None = None, market: str | None = None) -> pd.DataFrame:
    sales_where, sales_params = _sales_filters(year=year, market=market, category=None)
    df = query_sql_params(
        f"""
        SELECT
            s.EmployeeKey AS EmployeeKey,
            COALESCE(sp.Salesperson, 'Unknown') AS salesperson,
            COALESCE(sp.Title, 'Unknown') AS title,
            SUM(s.Sales) AS actual_sales
        FROM Sales s
        LEFT JOIN Salesperson sp ON s.EmployeeKey = sp.EmployeeKey
        LEFT JOIN Region r ON s.SalesTerritoryKey = r.SalesTerritoryKey
        LEFT JOIN Product p ON s.ProductKey = p.ProductKey
        WHERE {sales_where}
        GROUP BY s.EmployeeKey, salesperson, title
        ORDER BY actual_sales DESC, salesperson ASC
        """,
        sales_params,
    )
    if df.empty:
        return df

    df = df.copy()
    df["actual_sales"] = df["actual_sales"].fillna(0)
    return df[["EmployeeKey", "salesperson", "title", "actual_sales"]]


def top_salespersons_by_sales(year: str | None = None, market: str | None = None, top_n: int = 5) -> pd.DataFrame:
    summary = get_salesperson_actual_summary(year=year, market=market)
    if summary.empty:
        return summary
    summary = summary.loc[summary["actual_sales"] > 0].copy()
    return summary.sort_values(["actual_sales", "salesperson"], ascending=[False, True]).head(top_n)


def bottom_salespersons_by_sales(year: str | None = None, market: str | None = None, bottom_n: int = 5) -> pd.DataFrame:
    summary = get_salesperson_actual_summary(year=year, market=market)
    if summary.empty:
        return summary
    summary = summary.loc[summary["actual_sales"] > 0].copy()
    return summary.sort_values(["actual_sales", "salesperson"], ascending=[True, True]).head(bottom_n)


def get_salesperson_summary(year: str | None = None, market: str | None = None) -> pd.DataFrame:
    sales_where, sales_params = _sales_filters(year=year, market=market, category=None)
    actual_df = query_sql_params(
        f"""
        SELECT
            s.EmployeeKey AS EmployeeKey,
            COALESCE(sp.Salesperson, 'Unknown') AS salesperson,
            COALESCE(sp.Title, 'Unknown') AS title,
            SUM(s.Sales) AS actual_sales
        FROM Sales s
        LEFT JOIN Salesperson sp ON s.EmployeeKey = sp.EmployeeKey
        LEFT JOIN Region r ON s.SalesTerritoryKey = r.SalesTerritoryKey
        LEFT JOIN Product p ON s.ProductKey = p.ProductKey
        WHERE {sales_where}
        GROUP BY s.EmployeeKey, salesperson, title
        ORDER BY actual_sales DESC, salesperson ASC
        """,
        sales_params,
    )

    target_where, target_params = _target_filters(year=year, market=market)
    target_df = query_sql_params(
        f"""
        SELECT
            t.EmployeeID AS EmployeeKey,
            SUM(t.Target) AS target_sales
        FROM Targets t
        WHERE {target_where}
        GROUP BY t.EmployeeID
        """,
        target_params,
    )

    merged = pd.merge(actual_df, target_df, on="EmployeeKey", how="left")
    merged["target_sales"] = merged["target_sales"].fillna(0)
    merged["achievement_pct"] = merged.apply(
        lambda row: (row["actual_sales"] / row["target_sales"] * 100) if row["target_sales"] else 0.0,
        axis=1,
    )
    merged["actual_sales"] = merged["actual_sales"].fillna(0)
    return merged[["EmployeeKey", "salesperson", "title", "actual_sales", "target_sales", "achievement_pct"]]


def top_resellers_by_sales(year: str | None = None, market: str | None = None, category: str | None = None, top_n: int = 10) -> pd.DataFrame:
    summary = get_reseller_summary(year=year, market=market, category=category)
    if summary.empty:
        return summary
    return summary.sort_values(["total_sales", "reseller"], ascending=[False, True]).head(top_n)


def bottom_resellers_by_sales(year: str | None = None, market: str | None = None, category: str | None = None, bottom_n: int = 10) -> pd.DataFrame:
    summary = get_reseller_summary(year=year, market=market, category=category)
    if summary.empty:
        return summary
    summary = summary.loc[summary["total_sales"] > 0].copy()
    return summary.sort_values(["total_sales", "reseller"], ascending=[True, True]).head(bottom_n)


def bottom_resellers_by_margin(year: str | None = None, market: str | None = None, category: str | None = None, bottom_n: int = 10) -> pd.DataFrame:
    summary = get_reseller_summary(year=year, market=market, category=category)
    if summary.empty:
        return summary
    summary = summary.loc[summary["total_sales"] > 0].copy()
    return summary.sort_values(["profit_margin_pct", "reseller"], ascending=[True, True]).head(bottom_n)


def top_salespersons_by_achievement(year: str | None = None, market: str | None = None, top_n: int = 5) -> pd.DataFrame:
    summary = get_salesperson_summary(year=year, market=market)
    if summary.empty:
        return summary
    summary = summary.loc[summary["actual_sales"] > 0].copy()
    return summary.sort_values(["achievement_pct", "actual_sales"], ascending=[False, False]).head(top_n)


def bottom_salespersons_by_achievement(year: str | None = None, market: str | None = None, bottom_n: int = 5) -> pd.DataFrame:
    summary = get_salesperson_summary(year=year, market=market)
    if summary.empty:
        return summary
    summary = summary.loc[summary["actual_sales"] > 0].copy()
    return summary.sort_values(["achievement_pct", "actual_sales"], ascending=[True, True]).head(bottom_n)
