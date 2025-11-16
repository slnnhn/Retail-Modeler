-- Canonical Shipments Table
-- Tracks shipments from web and catalog sales

CREATE TABLE IF NOT EXISTS shipments AS
SELECT
    'WEB-' || CAST(ws_order_number AS VARCHAR) || '-' || CAST(ws_line_number AS VARCHAR) AS shipment_id,
    'WEB-' || CAST(ws_order_number AS VARCHAR) AS order_id,
    'web' AS sales_channel,
    dd_sold.d_date AS order_date,
    dd_ship.d_date AS ship_date,
    ws_bill_customer_sk AS bill_customer_key,
    ws_ship_customer_sk AS ship_customer_key,
    ws_item_sk AS item_key,
    ws_warehouse_sk AS warehouse_key,
    ws_quantity AS quantity_shipped,
    ws_ext_ship_cost AS shipping_cost,
    ws_ship_mode_sk AS ship_mode_key
FROM web_sales
LEFT JOIN date_dim dd_sold ON ws_sold_date_sk = dd_sold.d_date_sk
LEFT JOIN date_dim dd_ship ON ws_ship_date_sk = dd_ship.d_date_sk
WHERE ws_ship_date_sk IS NOT NULL

UNION ALL

SELECT
    'CATALOG-' || CAST(cs_order_number AS VARCHAR) || '-' || CAST(cs_item_sk AS VARCHAR) AS shipment_id,
    'CATALOG-' || CAST(cs_order_number AS VARCHAR) AS order_id,
    'catalog' AS sales_channel,
    dd_sold.d_date AS order_date,
    dd_ship.d_date AS ship_date,
    cs_bill_customer_sk AS bill_customer_key,
    cs_ship_customer_sk AS ship_customer_key,
    cs_item_sk AS item_key,
    cs_warehouse_sk AS warehouse_key,
    cs_quantity AS quantity_shipped,
    cs_ext_ship_cost AS shipping_cost,
    cs_ship_mode_sk AS ship_mode_key
FROM catalog_sales
LEFT JOIN date_dim dd_sold ON cs_sold_date_sk = dd_sold.d_date_sk
LEFT JOIN date_dim dd_ship ON cs_ship_date_sk = dd_ship.d_date_sk
WHERE cs_ship_date_sk IS NOT NULL;

-- Create indexes
CREATE INDEX idx_shipments_shipment_id ON shipments(shipment_id);
CREATE INDEX idx_shipments_order_id ON shipments(order_id);
CREATE INDEX idx_shipments_ship_date ON shipments(ship_date);
CREATE INDEX idx_shipments_warehouse_key ON shipments(warehouse_key);
CREATE INDEX idx_shipments_ship_customer_key ON shipments(ship_customer_key);
