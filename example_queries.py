import duckdb
import pandas as pd

# Connect to the database
db_path = r'C:\Users\Salen Nhean\Downloads\antm\antm_retail.duckdb'
conn = duckdb.connect(db_path, read_only=True)

print("="*80)
print("ANTM Retail Database - Example Queries")
print("="*80)

# Example 1: Top 10 Customers by Spending
print("\n1. Top 10 Customers by Total Spending")
print("-"*80)
query1 = """
SELECT
    c.customer_id,
    c.first_name || ' ' || c.last_name AS customer_name,
    c.city,
    c.state,
    COUNT(DISTINCT o.order_id) AS order_count,
    SUM(o.total_sales) AS total_spent,
    SUM(o.total_profit) AS total_profit
FROM customers c
JOIN orders o ON c.customer_key = o.customer_key
GROUP BY c.customer_key, c.customer_id, customer_name, c.city, c.state
ORDER BY total_spent DESC
LIMIT 10
"""
df1 = conn.execute(query1).df()
print(df1.to_string(index=False))

# Example 2: Sales by Channel
print("\n\n2. Sales Summary by Channel")
print("-"*80)
query2 = """
SELECT
    sales_channel,
    COUNT(DISTINCT order_id) AS order_count,
    SUM(total_sales) AS total_sales,
    SUM(total_profit) AS total_profit,
    AVG(total_sales) AS avg_order_value,
    SUM(total_profit) / NULLIF(SUM(total_sales), 0) * 100 AS profit_margin_pct
FROM orders
GROUP BY sales_channel
ORDER BY total_sales DESC
"""
df2 = conn.execute(query2).df()
print(df2.to_string(index=False))

# Example 3: Monthly Sales Trend
print("\n\n3. Monthly Sales Trend (Last 12 Months)")
print("-"*80)
query3 = """
SELECT
    YEAR(order_date) AS year,
    MONTH(order_date) AS month,
    COUNT(DISTINCT order_id) AS order_count,
    SUM(total_sales) AS total_sales,
    SUM(total_profit) AS total_profit
FROM orders
WHERE order_date IS NOT NULL
    AND order_date >= (SELECT MAX(order_date) - INTERVAL 12 MONTH FROM orders)
GROUP BY year, month
ORDER BY year, month
"""
df3 = conn.execute(query3).df()
print(df3.to_string(index=False))

# Example 4: Top Product Categories
print("\n\n4. Top 10 Product Categories by Revenue")
print("-"*80)
query4 = """
SELECT
    i.i_category AS category,
    COUNT(DISTINCT i.i_item_sk) AS product_count,
    SUM(oli.quantity) AS units_sold,
    SUM(oli.extended_sales_price) AS total_revenue,
    SUM(oli.net_profit) AS total_profit,
    AVG(oli.sales_price) AS avg_price
FROM order_line_items oli
JOIN item i ON oli.item_key = i.i_item_sk
GROUP BY i.i_category
ORDER BY total_revenue DESC
LIMIT 10
"""
df4 = conn.execute(query4).df()
print(df4.to_string(index=False))

# Example 5: Return Analysis
print("\n\n5. Returns Analysis by Sales Channel")
print("-"*80)
query5 = """
SELECT
    sales_channel,
    SUM(CASE WHEN transaction_type = 'sale' THEN quantity ELSE 0 END) AS units_sold,
    ABS(SUM(CASE WHEN transaction_type = 'return' THEN quantity ELSE 0 END)) AS units_returned,
    ROUND(100.0 * ABS(SUM(CASE WHEN transaction_type = 'return' THEN quantity ELSE 0 END)) /
          NULLIF(SUM(CASE WHEN transaction_type = 'sale' THEN quantity ELSE 0 END), 0), 2) AS return_rate_pct
FROM transactions
GROUP BY sales_channel
ORDER BY return_rate_pct DESC
"""
df5 = conn.execute(query5).df()
print(df5.to_string(index=False))

# Example 6: Current Inventory Value by Warehouse
print("\n\n6. Current Inventory Value by Warehouse")
print("-"*80)
query6 = """
SELECT
    warehouse_name,
    warehouse_state,
    COUNT(DISTINCT item_key) AS unique_items,
    SUM(quantity_on_hand) AS total_units,
    SUM(quantity_on_hand * current_price) AS inventory_value
FROM inventory_snapshots
WHERE snapshot_date = (SELECT MAX(snapshot_date) FROM inventory_snapshots)
GROUP BY warehouse_name, warehouse_state
ORDER BY inventory_value DESC
"""
df6 = conn.execute(query6).df()
print(df6.to_string(index=False))

# Example 7: Customer Demographics
print("\n\n7. Customer Demographics Summary")
print("-"*80)
query7 = """
SELECT
    gender,
    marital_status,
    COUNT(*) AS customer_count,
    AVG((income_lower_bound + income_upper_bound) / 2) AS avg_income,
    COUNT(*) * 100.0 / SUM(COUNT(*)) OVER () AS pct_of_total
FROM customers
WHERE gender IS NOT NULL AND marital_status IS NOT NULL
GROUP BY gender, marital_status
ORDER BY customer_count DESC
"""
df7 = conn.execute(query7).df()
print(df7.to_string(index=False))

conn.close()

print("\n" + "="*80)
print("Query execution complete!")
print("="*80)
