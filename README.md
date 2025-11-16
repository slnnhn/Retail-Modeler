# ANTM Retail Database - DuckDB Setup

This database contains retail transaction data from multiple sales channels (store, web, catalog) organized into canonical tables for easy analysis.

## Database Structure

### Base Tables (from Parquet files)
- `customer`, `customer_address`, `customer_demographics`, `household_demographics`, `income_band`
- `store_sales`, `store_returns`, `web_sales`, `catalog_sales`
- `item`, `inventory`, `store`, `warehouse`
- `date_dim`, `promotion`, `reason`

### Canonical Tables (denormalized for analysis)

#### 1. **customers** (80,906 rows)
Comprehensive customer profile combining demographic, address, and income data.

**Key columns:**
- `customer_key`, `customer_id`, `email`
- `first_name`, `last_name`, `gender`, `birth_year`
- `city`, `state`, `zip`, `country`
- `education_status`, `marital_status`, `income_lower_bound`, `income_upper_bound`

#### 2. **orders** (887,562 rows)
Order-level summary across all sales channels.

**Key columns:**
- `order_id`, `sales_channel` (store/web/catalog)
- `order_date`, `ship_date`, `customer_key`
- `line_item_count`, `total_sales`, `total_profit`

#### 3. **order_line_items** (890,704 rows)
Individual line items from all orders across all channels.

**Key columns:**
- `order_id`, `line_item_id`, `sales_channel`
- `order_date`, `customer_key`, `item_key`
- `quantity`, `sales_price`, `discount_amount`, `net_profit`

#### 4. **transactions** (1,049,703 rows)
Complete transaction ledger including sales and returns.

**Key columns:**
- `transaction_id`, `transaction_type` (sale/return)
- `sales_channel`, `transaction_date`
- `customer_key`, `item_key`, `amount`, `profit`

#### 5. **inventory_snapshots** (270,000 rows)
Inventory levels over time with product details.

**Key columns:**
- `snapshot_date`, `item_key`, `warehouse_key`
- `product_name`, `brand`, `category`, `quantity_on_hand`

#### 6. **shipments** (214,970 rows)
Shipment tracking for web and catalog orders.

**Key columns:**
- `shipment_id`, `order_id`, `ship_date`
- `warehouse_key`, `quantity_shipped`, `shipping_cost`

## Getting Started

### Connect to the Database

```python
import duckdb

# Connect to the database
conn = duckdb.connect('antm_retail.duckdb')

# Run queries
result = conn.execute("SELECT * FROM customers LIMIT 5").fetchall()
print(result)

conn.close()
```

## Example Queries

### Customer Analysis

```sql
-- Top 10 customers by total spending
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
LIMIT 10;
```

```sql
-- Customer demographics breakdown
SELECT
    gender,
    marital_status,
    education_status,
    COUNT(*) AS customer_count,
    AVG(income_lower_bound) AS avg_income_lower,
    AVG(income_upper_bound) AS avg_income_upper
FROM customers
WHERE gender IS NOT NULL
GROUP BY gender, marital_status, education_status
ORDER BY customer_count DESC;
```

### Sales Analysis

```sql
-- Monthly sales by channel
SELECT
    sales_channel,
    YEAR(order_date) AS year,
    MONTH(order_date) AS month,
    COUNT(DISTINCT order_id) AS order_count,
    SUM(total_sales) AS total_sales,
    SUM(total_profit) AS total_profit,
    AVG(total_sales) AS avg_order_value
FROM orders
WHERE order_date IS NOT NULL
GROUP BY sales_channel, year, month
ORDER BY year, month, sales_channel;
```

```sql
-- Top selling products
SELECT
    i.product_name,
    i.category,
    i.brand,
    SUM(oli.quantity) AS units_sold,
    SUM(oli.extended_sales_price) AS total_revenue,
    SUM(oli.net_profit) AS total_profit
FROM order_line_items oli
JOIN item i ON oli.item_key = i.i_item_sk
GROUP BY i.i_item_sk, i.product_name, i.category, i.brand
ORDER BY total_revenue DESC
LIMIT 20;
```

### Transaction Analysis

```sql
-- Sales vs Returns analysis
SELECT
    sales_channel,
    transaction_type,
    COUNT(*) AS transaction_count,
    SUM(quantity) AS total_quantity,
    SUM(amount) AS total_amount,
    SUM(profit) AS total_profit
FROM transactions
GROUP BY sales_channel, transaction_type
ORDER BY sales_channel, transaction_type;
```

```sql
-- Return rate by product category
SELECT
    i.category,
    SUM(CASE WHEN t.transaction_type = 'sale' THEN t.quantity ELSE 0 END) AS units_sold,
    ABS(SUM(CASE WHEN t.transaction_type = 'return' THEN t.quantity ELSE 0 END)) AS units_returned,
    ROUND(100.0 * ABS(SUM(CASE WHEN t.transaction_type = 'return' THEN t.quantity ELSE 0 END)) /
          NULLIF(SUM(CASE WHEN t.transaction_type = 'sale' THEN t.quantity ELSE 0 END), 0), 2) AS return_rate_pct
FROM transactions t
JOIN item i ON t.item_key = i.i_item_sk
GROUP BY i.category
ORDER BY return_rate_pct DESC;
```

### Inventory Analysis

```sql
-- Current inventory by warehouse
SELECT
    warehouse_name,
    warehouse_city,
    warehouse_state,
    category,
    COUNT(DISTINCT item_key) AS unique_items,
    SUM(quantity_on_hand) AS total_units,
    SUM(quantity_on_hand * current_price) AS inventory_value
FROM inventory_snapshots
WHERE snapshot_date = (SELECT MAX(snapshot_date) FROM inventory_snapshots)
GROUP BY warehouse_name, warehouse_city, warehouse_state, category
ORDER BY inventory_value DESC;
```

```sql
-- Low stock items (bottom 10%)
WITH stock_levels AS (
    SELECT
        item_key,
        product_name,
        brand,
        category,
        warehouse_name,
        quantity_on_hand,
        NTILE(10) OVER (PARTITION BY warehouse_key ORDER BY quantity_on_hand) AS stock_decile
    FROM inventory_snapshots
    WHERE snapshot_date = (SELECT MAX(snapshot_date) FROM inventory_snapshots)
)
SELECT *
FROM stock_levels
WHERE stock_decile = 1
ORDER BY quantity_on_hand
LIMIT 50;
```

### Shipping Analysis

```sql
-- Average shipping time by warehouse
SELECT
    w.warehouse_name,
    w.warehouse_state,
    COUNT(*) AS shipment_count,
    AVG(DATEDIFF('day', s.order_date, s.ship_date)) AS avg_days_to_ship,
    SUM(s.shipping_cost) AS total_shipping_cost,
    AVG(s.shipping_cost) AS avg_shipping_cost
FROM shipments s
JOIN warehouse w ON s.warehouse_key = w.w_warehouse_sk
WHERE s.order_date IS NOT NULL AND s.ship_date IS NOT NULL
GROUP BY w.warehouse_name, w.warehouse_state
ORDER BY avg_days_to_ship;
```

## Rebuilding the Database

To rebuild the database from scratch:

1. Run the setup script:
   ```bash
   python setup_duckdb.py
   ```

2. Run the migrations:
   ```bash
   python run_migrations.py
   ```

## SQL Migration Files

All canonical table definitions are in the `sql/` directory:
- `01_customers.sql` - Customer master table
- `02_orders_and_line_items.sql` - Orders and line items
- `03_inventory_snapshots.sql` - Inventory tracking
- `04_shipments.sql` - Shipment tracking
- `05_transactions.sql` - Transaction ledger

These files can be modified and re-run to update the table structures.

## Data Summary

- **Time Period**: 2018-2023 (6 years)
- **Customers**: 80,906
- **Products**: 9,003
- **Stores**: 6
- **Warehouses**: 5
- **Total Transactions**: 1,049,703 (890,704 sales + 158,999 returns)
- **Total Orders**: 887,562
- **Sales Channels**: Store, Web, Catalog
