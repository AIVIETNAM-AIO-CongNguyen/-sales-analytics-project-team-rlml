# Import pandas để đọc kết quả SQL thành DataFrame.
import pandas as pd


def _read_v_sales_detail(conn, cols=None, year=None, market=None, category=None):
    """Đọc toàn bộ view `v_sales_detail` (hoặc chỉ một số cột) vào DataFrame.

    Thực hiện ở Python để có thể xử lý linh hoạt (VD. kiểm tra tồn tại SalesOrderNumber).
    """
    must_filter = year is not None or market is not None or category is not None
    if cols is None or must_filter:
        query = "SELECT * FROM v_sales_detail"
    else:
        cols_sql = ", ".join(cols)
        query = f"SELECT {cols_sql} FROM v_sales_detail"

    df = pd.read_sql_query(query, conn)

    if year is not None and "OrderDate" in df.columns:
        order_year = pd.to_datetime(df["OrderDate"], errors="coerce").dt.year.astype("Int64").astype(str)
        df = df.loc[order_year == str(year)]

    if market is not None and "Region" in df.columns:
        df = df.loc[df["Region"] == market]

    if category is not None and "Category" in df.columns:
        df = df.loc[df["Category"] == category]

    if cols is not None:
        available_cols = [c for c in cols if c in df.columns]
        df = df[available_cols]

    return df


def get_revenue_profit_by_subcategory(conn, year=None, market=None, category=None):
    df = _read_v_sales_detail(
        conn,
        cols=["Subcategory", "Sales", "Cost"],
        year=year,
        market=market,
        category=category,
    )
    grouped = df.groupby("Subcategory").agg(
        revenue=("Sales", "sum"),
        cost=("Cost", "sum"),
        total_rows=("Sales", "count"),
    )
    grouped = grouped.reset_index()
    grouped["profit"] = grouped["revenue"] - grouped["cost"]
    grouped = grouped.sort_values("revenue", ascending=False)
    return grouped[["Subcategory", "revenue", "profit", "total_rows"]].rename(columns={"Subcategory": "subcategory", "total_rows": "total_rows"})


def get_revenue_by_category(conn, year=None, market=None, category=None):
    df = _read_v_sales_detail(
        conn,
        cols=["Category", "Sales"],
        year=year,
        market=market,
        category=category,
    )
    grouped = df.groupby("Category").agg(revenue=("Sales", "sum"))
    grouped = grouped.reset_index().sort_values("revenue", ascending=False)
    return grouped.rename(columns={"Category": "category"})


def get_revenue_profit_by_category(conn, year=None, market=None, category=None):
    df = _read_v_sales_detail(
        conn,
        cols=["Category", "Sales", "Cost"],
        year=year,
        market=market,
        category=category,
    )
    grouped = df.groupby("Category").agg(
        revenue=("Sales", "sum"),
        cost=("Cost", "sum"),
        total_rows=("Sales", "count"),
    )
    grouped = grouped.reset_index()
    grouped["profit"] = grouped["revenue"] - grouped["cost"]
    grouped = grouped.sort_values("revenue", ascending=False)
    return grouped[["Category", "revenue", "profit", "total_rows"]].rename(columns={"Category": "category"})


def get_aov_by_category(conn, year=None, market=None, category=None):
    # AOV: tổng doanh thu / số order. Nếu không có SalesOrderNumber, fallback về số dòng.
    df = _read_v_sales_detail(
        conn,
        cols=["Category", "Sales", "SalesOrderNumber"],
        year=year,
        market=market,
        category=category,
    )

    if "SalesOrderNumber" in df.columns:
        orders = df.groupby(["Category", "SalesOrderNumber"])['Sales'].sum().reset_index()
        grouped = orders.groupby('Category').agg(total_revenue=('Sales', 'sum'), total_orders=('SalesOrderNumber', 'nunique'))
    else:
        grouped = df.groupby('Category').agg(total_revenue=('Sales', 'sum'), total_orders=('Sales', 'count'))

    grouped = grouped.reset_index()
    grouped['AOV'] = grouped['total_revenue'] / grouped['total_orders'].replace(0, pd.NA)
    return grouped.rename(columns={"Category": "category"})


def get_profit_orders_subcategory(conn, year=None, market=None, category=None):
    # Trả DataFrame gồm: subcategory, total_orders, profit, revenue
    df = _read_v_sales_detail(
        conn,
        cols=["Subcategory", "Sales", "Cost", "SalesOrderNumber"],
        year=year,
        market=market,
        category=category,
    )

    if "SalesOrderNumber" in df.columns:
        orders = df.groupby(["Subcategory", "SalesOrderNumber"])[['Sales', 'Cost']].sum().reset_index()
        grouped = orders.groupby('Subcategory').agg(revenue=('Sales', 'sum'), cost=('Cost', 'sum'), total_orders=('SalesOrderNumber', 'nunique'))
    else:
        grouped = df.groupby('Subcategory').agg(revenue=('Sales', 'sum'), cost=('Cost', 'sum'), total_orders=('Sales', 'count'))

    grouped = grouped.reset_index()
    grouped['profit'] = grouped['revenue'] - grouped['cost']
    return grouped.sort_values('revenue', ascending=False).rename(columns={"Subcategory": "subcategory"})


def get_profit_orders_category(conn, year=None, market=None, category=None):
    # Trả DataFrame gồm: category, total_orders, profit, revenue
    df = _read_v_sales_detail(
        conn,
        cols=["Category", "Sales", "Cost", "SalesOrderNumber"],
        year=year,
        market=market,
        category=category,
    )

    if "SalesOrderNumber" in df.columns:
        orders = df.groupby(["Category", "SalesOrderNumber"])[['Sales', 'Cost']].sum().reset_index()
        grouped = orders.groupby('Category').agg(
            revenue=('Sales', 'sum'),
            cost=('Cost', 'sum'),
            total_orders=('SalesOrderNumber', 'nunique'),
        )
    else:
        grouped = df.groupby('Category').agg(
            revenue=('Sales', 'sum'),
            cost=('Cost', 'sum'),
            total_orders=('Sales', 'count'),
        )

    grouped = grouped.reset_index()
    grouped['profit'] = grouped['revenue'] - grouped['cost']
    return grouped.sort_values('revenue', ascending=False).rename(columns={"Category": "category"})


def get_top_products_by_revenue(conn, year=None, market=None, category=None, top_n=10):
    top_n = int(top_n)
    df = _read_v_sales_detail(
        conn,
        cols=["Product", "Sales"],
        year=year,
        market=market,
        category=category,
    )
    grouped = df.groupby('Product').agg(revenue=('Sales', 'sum')).reset_index().sort_values('revenue', ascending=False).head(top_n)
    return grouped.rename(columns={"Product": "product"})


def get_bottom_products_by_revenue(conn, year=None, market=None, category=None, bottom_n=10):
    bottom_n = int(bottom_n)
    df = _read_v_sales_detail(
        conn,
        cols=["Product", "Sales"],
        year=year,
        market=market,
        category=category,
    )
    grouped = df.groupby('Product').agg(revenue=('Sales', 'sum')).reset_index().sort_values('revenue', ascending=True).head(bottom_n)
    return grouped.rename(columns={"Product": "product"})


def main():
    from src.data.db_connection import get_connection

    conn = get_connection()

    print(get_revenue_profit_by_subcategory(conn).head())
    print(get_revenue_profit_by_category(conn).head())
    print(get_revenue_by_category(conn).head())
    print(get_aov_by_category(conn).head())
    print(get_profit_orders_subcategory(conn).head())
    print(get_profit_orders_category(conn).head())
    print(get_top_products_by_revenue(conn, top_n=10).head())
    print(get_bottom_products_by_revenue(conn, bottom_n=10).head())

    conn.close()


if __name__ == "__main__":
    main()