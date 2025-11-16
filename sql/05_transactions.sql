-- Canonical Transactions Table
-- Combines all sales and returns into a single transaction ledger

CREATE TABLE IF NOT EXISTS transactions AS
-- Store Sales
SELECT
    'STORE-SALE-' || CAST(ss_ticket_number AS VARCHAR) || '-' || CAST(ss_item_sk AS VARCHAR) AS transaction_id,
    'STORE-' || CAST(ss_ticket_number AS VARCHAR) AS order_id,
    'sale' AS transaction_type,
    'store' AS sales_channel,
    dd.d_date AS transaction_date,
    dd.d_year AS year,
    dd.d_qoy AS quarter,
    dd.d_moy AS month,
    ss_customer_sk AS customer_key,
    ss_item_sk AS item_key,
    ss_store_sk AS location_key,
    NULL AS warehouse_key,
    ss_promo_sk AS promo_key,
    NULL AS return_reason_key,
    ss_quantity AS quantity,
    ss_sales_price AS unit_price,
    ss_ext_sales_price AS amount,
    ss_ext_discount_amt AS discount_amount,
    ss_ext_tax AS tax_amount,
    ss_coupon_amt AS coupon_amount,
    NULL AS shipping_cost,
    ss_net_paid AS net_amount,
    ss_net_paid_inc_tax AS net_amount_inc_tax,
    ss_net_profit AS profit
FROM store_sales
LEFT JOIN date_dim dd ON ss_sold_date_sk = dd.d_date_sk

UNION ALL

-- Store Returns
SELECT
    'STORE-RETURN-' || CAST(sr_ticket_number AS VARCHAR) || '-' || CAST(sr_item_sk AS VARCHAR) AS transaction_id,
    'STORE-' || CAST(sr_ticket_number AS VARCHAR) AS order_id,
    'return' AS transaction_type,
    'store' AS sales_channel,
    dd.d_date AS transaction_date,
    dd.d_year AS year,
    dd.d_qoy AS quarter,
    dd.d_moy AS month,
    sr_customer_sk AS customer_key,
    sr_item_sk AS item_key,
    sr_store_sk AS location_key,
    NULL AS warehouse_key,
    NULL AS promo_key,
    sr_reason_sk AS return_reason_key,
    -sr_return_quantity AS quantity,  -- Negative for returns
    NULL AS unit_price,
    -sr_return_amt AS amount,  -- Negative for returns
    NULL AS discount_amount,
    -sr_return_tax AS tax_amount,
    NULL AS coupon_amount,
    NULL AS shipping_cost,
    -sr_return_amt AS net_amount,  -- Negative for returns
    -sr_return_amt_inc_tax AS net_amount_inc_tax,
    -sr_net_loss AS profit  -- Negative for returns
FROM store_returns
LEFT JOIN date_dim dd ON sr_returned_date_sk = dd.d_date_sk

UNION ALL

-- Web Sales
SELECT
    'WEB-SALE-' || CAST(ws_order_number AS VARCHAR) || '-' || CAST(ws_line_number AS VARCHAR) AS transaction_id,
    'WEB-' || CAST(ws_order_number AS VARCHAR) AS order_id,
    'sale' AS transaction_type,
    'web' AS sales_channel,
    dd.d_date AS transaction_date,
    dd.d_year AS year,
    dd.d_qoy AS quarter,
    dd.d_moy AS month,
    ws_bill_customer_sk AS customer_key,
    ws_item_sk AS item_key,
    NULL AS location_key,
    ws_warehouse_sk AS warehouse_key,
    ws_promo_sk AS promo_key,
    NULL AS return_reason_key,
    ws_quantity AS quantity,
    ws_sales_price AS unit_price,
    ws_ext_sales_price AS amount,
    ws_ext_discount_amt AS discount_amount,
    ws_ext_tax AS tax_amount,
    ws_coupon_amt AS coupon_amount,
    ws_ext_ship_cost AS shipping_cost,
    ws_net_paid AS net_amount,
    ws_net_paid_inc_tax AS net_amount_inc_tax,
    ws_net_profit AS profit
FROM web_sales
LEFT JOIN date_dim dd ON ws_sold_date_sk = dd.d_date_sk

UNION ALL

-- Catalog Sales
SELECT
    'CATALOG-SALE-' || CAST(cs_order_number AS VARCHAR) || '-' || CAST(cs_item_sk AS VARCHAR) AS transaction_id,
    'CATALOG-' || CAST(cs_order_number AS VARCHAR) AS order_id,
    'sale' AS transaction_type,
    'catalog' AS sales_channel,
    dd.d_date AS transaction_date,
    dd.d_year AS year,
    dd.d_qoy AS quarter,
    dd.d_moy AS month,
    cs_bill_customer_sk AS customer_key,
    cs_item_sk AS item_key,
    NULL AS location_key,
    cs_warehouse_sk AS warehouse_key,
    cs_promo_sk AS promo_key,
    NULL AS return_reason_key,
    cs_quantity AS quantity,
    cs_sales_price AS unit_price,
    cs_ext_sales_price AS amount,
    cs_ext_discount_amt AS discount_amount,
    cs_ext_tax AS tax_amount,
    cs_coupon_amt AS coupon_amount,
    cs_ext_ship_cost AS shipping_cost,
    cs_net_paid AS net_amount,
    cs_net_paid_inc_tax AS net_amount_inc_tax,
    cs_net_profit AS profit
FROM catalog_sales
LEFT JOIN date_dim dd ON cs_sold_date_sk = dd.d_date_sk;

-- Create indexes
CREATE INDEX idx_transactions_transaction_id ON transactions(transaction_id);
CREATE INDEX idx_transactions_order_id ON transactions(order_id);
CREATE INDEX idx_transactions_transaction_type ON transactions(transaction_type);
CREATE INDEX idx_transactions_transaction_date ON transactions(transaction_date);
CREATE INDEX idx_transactions_customer_key ON transactions(customer_key);
CREATE INDEX idx_transactions_item_key ON transactions(item_key);
CREATE INDEX idx_transactions_sales_channel ON transactions(sales_channel);
CREATE INDEX idx_transactions_year_month ON transactions(year, month);
