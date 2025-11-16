-- Canonical Inventory Snapshots Table
-- Denormalizes inventory data with dates, items, and warehouse information

CREATE TABLE IF NOT EXISTS inventory_snapshots AS
SELECT
    -- Composite key
    inv.inv_date_sk || '-' || inv.inv_item_sk || '-' || inv.inv_warehouse_sk AS snapshot_id,

    -- Date information
    dd.d_date AS snapshot_date,
    dd.d_year AS year,
    dd.d_qoy AS quarter,
    dd.d_moy AS month,
    dd.d_week_seq AS week_number,

    -- Item information
    inv.inv_item_sk AS item_key,
    i.i_item_id AS item_id,
    i.i_product_name AS product_name,
    i.i_brand AS brand,
    i.i_category AS category,
    i.i_class AS class,
    i.i_color AS color,
    i.i_size AS size,
    i.i_current_price AS current_price,
    i.i_wholesale_cost AS wholesale_cost,

    -- Warehouse information
    inv.inv_warehouse_sk AS warehouse_key,
    w.w_warehouse_id AS warehouse_id,
    w.w_warehouse_name AS warehouse_name,
    w.w_city AS warehouse_city,
    w.w_state AS warehouse_state,
    w.w_country AS warehouse_country,

    -- Inventory quantity
    inv.inv_quantity_on_hand AS quantity_on_hand

FROM inventory inv
LEFT JOIN date_dim dd ON inv.inv_date_sk = dd.d_date_sk
LEFT JOIN item i ON inv.inv_item_sk = i.i_item_sk
LEFT JOIN warehouse w ON inv.inv_warehouse_sk = w.w_warehouse_sk;

-- Create indexes
CREATE INDEX idx_inventory_snapshots_snapshot_date ON inventory_snapshots(snapshot_date);
CREATE INDEX idx_inventory_snapshots_item_key ON inventory_snapshots(item_key);
CREATE INDEX idx_inventory_snapshots_warehouse_key ON inventory_snapshots(warehouse_key);
CREATE INDEX idx_inventory_snapshots_category ON inventory_snapshots(category);
CREATE INDEX idx_inventory_snapshots_brand ON inventory_snapshots(brand);
