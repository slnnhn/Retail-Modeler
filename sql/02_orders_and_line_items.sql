-- Canonical Orders and Order Line Items Tables
-- Unifies store_sales, web_sales, and catalog_sales into a single orders model

-- First, create unified order_line_items table combining all sales channels
CREATE TABLE IF NOT EXISTS order_line_items AS
-- Store Sales
SELECT
    'STORE-' || CAST(ss_ticket_number AS VARCHAR) AS order_id,
    'STORE-' || CAST(ss_ticket_number AS VARCHAR) || '-' || CAST(ss_item_sk AS VARCHAR) AS line_item_id,
    'store' AS sales_channel,
    dd.d_date AS order_date,
    NULL AS ship_date,
    ss_customer_sk AS customer_key,
    ss_item_sk AS item_key,
    ss_store_sk AS location_key,
    NULL AS warehouse_key,
    ss_promo_sk AS promo_key,
    ss_quantity AS quantity,
    ss_wholesale_cost AS wholesale_cost,
    ss_list_price AS list_price,
    ss_sales_price AS sales_price,
    ss_ext_discount_amt AS discount_amount,
    ss_ext_sales_price AS extended_sales_price,
    ss_ext_wholesale_cost AS extended_wholesale_cost,
    ss_ext_list_price AS extended_list_price,
    ss_ext_tax AS tax_amount,
    ss_coupon_amt AS coupon_amount,
    NULL AS shipping_cost,
    ss_net_paid AS net_paid,
    ss_net_paid_inc_tax AS net_paid_inc_tax,
    ss_net_profit AS net_profit
FROM store_sales
LEFT JOIN date_dim dd ON ss_sold_date_sk = dd.d_date_sk

UNION ALL

-- Web Sales
SELECT
    'WEB-' || CAST(ws_order_number AS VARCHAR) AS order_id,
    'WEB-' || CAST(ws_order_number AS VARCHAR) || '-' || CAST(ws_line_number AS VARCHAR) AS line_item_id,
    'web' AS sales_channel,
    dd1.d_date AS order_date,
    dd2.d_date AS ship_date,
    ws_bill_customer_sk AS customer_key,
    ws_item_sk AS item_key,
    NULL AS location_key,
    ws_warehouse_sk AS warehouse_key,
    ws_promo_sk AS promo_key,
    ws_quantity AS quantity,
    ws_wholesale_cost AS wholesale_cost,
    ws_list_price AS list_price,
    ws_sales_price AS sales_price,
    ws_ext_discount_amt AS discount_amount,
    ws_ext_sales_price AS extended_sales_price,
    ws_ext_wholesale_cost AS extended_wholesale_cost,
    ws_ext_list_price AS extended_list_price,
    ws_ext_tax AS tax_amount,
    ws_coupon_amt AS coupon_amount,
    ws_ext_ship_cost AS shipping_cost,
    ws_net_paid AS net_paid,
    ws_net_paid_inc_tax AS net_paid_inc_tax,
    ws_net_profit AS net_profit
FROM web_sales
LEFT JOIN date_dim dd1 ON ws_sold_date_sk = dd1.d_date_sk
LEFT JOIN date_dim dd2 ON ws_ship_date_sk = dd2.d_date_sk

UNION ALL

-- Catalog Sales
SELECT
    'CATALOG-' || CAST(cs_order_number AS VARCHAR) AS order_id,
    'CATALOG-' || CAST(cs_order_number AS VARCHAR) || '-' || CAST(cs_item_sk AS VARCHAR) AS line_item_id,
    'catalog' AS sales_channel,
    dd1.d_date AS order_date,
    dd2.d_date AS ship_date,
    cs_bill_customer_sk AS customer_key,
    cs_item_sk AS item_key,
    NULL AS location_key,
    cs_warehouse_sk AS warehouse_key,
    cs_promo_sk AS promo_key,
    cs_quantity AS quantity,
    cs_wholesale_cost AS wholesale_cost,
    cs_list_price AS list_price,
    cs_sales_price AS sales_price,
    cs_ext_discount_amt AS discount_amount,
    cs_ext_sales_price AS extended_sales_price,
    cs_ext_wholesale_cost AS extended_wholesale_cost,
    cs_ext_list_price AS extended_list_price,
    cs_ext_tax AS tax_amount,
    cs_coupon_amt AS coupon_amount,
    cs_ext_ship_cost AS shipping_cost,
    cs_net_paid AS net_paid,
    cs_net_paid_inc_tax AS net_paid_inc_tax,
    cs_net_profit AS net_profit
FROM catalog_sales
LEFT JOIN date_dim dd1 ON cs_sold_date_sk = dd1.d_date_sk
LEFT JOIN date_dim dd2 ON cs_ship_date_sk = dd2.d_date_sk;

-- Create orders summary table (one row per order)
CREATE TABLE IF NOT EXISTS orders AS
SELECT
    order_id,
    sales_channel,
    MIN(order_date) AS order_date,
    MAX(ship_date) AS ship_date,
    customer_key,
    location_key,
    warehouse_key,
    COUNT(*) AS line_item_count,
    SUM(quantity) AS total_quantity,
    SUM(extended_sales_price) AS total_sales,
    SUM(discount_amount) AS total_discount,
    SUM(tax_amount) AS total_tax,
    SUM(coupon_amount) AS total_coupon,
    SUM(shipping_cost) AS total_shipping,
    SUM(net_paid) AS total_net_paid,
    SUM(net_paid_inc_tax) AS total_net_paid_inc_tax,
    SUM(net_profit) AS total_profit
FROM order_line_items
GROUP BY
    order_id,
    sales_channel,
    customer_key,
    location_key,
    warehouse_key;

-- Create indexes
CREATE INDEX idx_order_line_items_order_id ON order_line_items(order_id);
CREATE INDEX idx_order_line_items_customer_key ON order_line_items(customer_key);
CREATE INDEX idx_order_line_items_item_key ON order_line_items(item_key);
CREATE INDEX idx_order_line_items_order_date ON order_line_items(order_date);

CREATE INDEX idx_orders_order_id ON orders(order_id);
CREATE INDEX idx_orders_customer_key ON orders(customer_key);
CREATE INDEX idx_orders_order_date ON orders(order_date);
CREATE INDEX idx_orders_sales_channel ON orders(sales_channel);
