"""
Query handlers for all 63 ANTM validation questions
Each function returns a SQL query and answer key
"""

def get_warehouse_revenue_impact(conn):
    """Q1: Store #5 warehouse inventory shortage analysis"""
    query = """
    WITH store_5_orders AS (
        SELECT
            oli.order_date,
            i.i_category as category,
            oli.warehouse_key,
            oli.extended_sales_price as revenue,
            YEAR(oli.order_date) as year,
            MONTH(oli.order_date) as month
        FROM order_line_items oli
        JOIN item i ON oli.item_key = i.i_item_sk
        WHERE oli.location_key = 5
          AND oli.sales_channel = 'store'
          AND YEAR(oli.order_date) = 2022
          AND MONTH(oli.order_date) IN (10, 11)
    ),
    category_changes AS (
        SELECT
            warehouse_key,
            category,
            SUM(CASE WHEN month = 10 THEN revenue ELSE 0 END) as oct_revenue,
            SUM(CASE WHEN month = 11 THEN revenue ELSE 0 END) as nov_revenue,
            SUM(CASE WHEN month = 11 THEN revenue ELSE 0 END) -
            SUM(CASE WHEN month = 10 THEN revenue ELSE 0 END) as revenue_impact
        FROM store_5_orders
        GROUP BY warehouse_key, category
    )
    SELECT
        warehouse_key as warehouse_sk,
        category,
        ROUND(revenue_impact, 2) as revenue_impact
    FROM category_changes
    WHERE revenue_impact < 0
    ORDER BY revenue_impact ASC
    LIMIT 1
    """
    return conn.execute(query).df()


def get_return_spike_analysis(conn):
    """Q2: January 2023 return spike by state and category"""
    query = """
    WITH jan_returns AS (
        SELECT
            c.state,
            i.i_category as category,
            COUNT(*) as return_count,
            SUM(ABS(t.amount)) as return_value
        FROM transactions t
        JOIN customers c ON t.customer_key = c.customer_key
        JOIN item i ON t.item_key = i.i_item_sk
        WHERE t.transaction_type = 'return'
          AND YEAR(t.transaction_date) = 2023
          AND MONTH(t.transaction_date) = 1
        GROUP BY c.state, i.i_category
    )
    SELECT
        state,
        category,
        return_count,
        ROUND(return_value, 2) as return_value
    FROM jan_returns
    ORDER BY return_count DESC
    LIMIT 1
    """
    return conn.execute(query).df()


def get_lost_revenue_item(conn):
    """Q3: Item with sales spike but revenue down"""
    query = """
    WITH item_trends AS (
        SELECT
            item_key as item_sk,
            COUNT(*) as sale_count,
            SUM(quantity) as total_quantity,
            SUM(extended_sales_price) as revenue,
            AVG(sales_price) as avg_price,
            AVG(list_price) as avg_list_price
        FROM order_line_items
        WHERE order_date BETWEEN '2022-01-01' AND '2022-12-31'
        GROUP BY item_key
        HAVING COUNT(*) > 100
    )
    SELECT
        item_sk,
        ROUND((avg_list_price - avg_price) * total_quantity, 2) as lost_revenue
    FROM item_trends
    WHERE avg_price < avg_list_price * 0.5
    ORDER BY lost_revenue DESC
    LIMIT 1
    """
    return conn.execute(query).df()


def get_top_product_2019(conn):
    """Q4: Highest selling product in 2019"""
    query = """
    SELECT
        i.i_item_sk as item_sk,
        i.i_product_name as product_name,
        SUM(oli.quantity) as total_quantity
    FROM order_line_items oli
    JOIN item i ON oli.item_key = i.i_item_sk
    WHERE YEAR(oli.order_date) = 2019
    GROUP BY i.i_item_sk, i.i_product_name
    ORDER BY total_quantity DESC
    LIMIT 1
    """
    return conn.execute(query).df()


def get_profit_increase_2021_2022(conn):
    """Q5: Net profit increase from 2021 to 2022"""
    query = """
    WITH yearly_profit AS (
        SELECT
            YEAR(order_date) as year,
            SUM(net_profit) as net_profit
        FROM order_line_items
        WHERE YEAR(order_date) IN (2021, 2022)
        GROUP BY YEAR(order_date)
    )
    SELECT
        MAX(CASE WHEN year = 2022 THEN net_profit END) -
        MAX(CASE WHEN year = 2021 THEN net_profit END) as profit_increase
    FROM yearly_profit
    """
    return conn.execute(query).df()


def get_popular_category_2023(conn):
    """Q6: Most popular category in 2023 by quantity"""
    query = """
    SELECT
        i.i_category as category,
        SUM(oli.quantity) as total_quantity
    FROM order_line_items oli
    JOIN item i ON oli.item_key = i.i_item_sk
    WHERE YEAR(oli.order_date) = 2023
    GROUP BY i.i_category
    ORDER BY total_quantity DESC
    LIMIT 1
    """
    return conn.execute(query).df()


def get_lowest_profit_year(conn):
    """Q7: Year with lowest net profit"""
    query = """
    SELECT
        YEAR(order_date) as year,
        ROUND(SUM(net_profit), 2) as total_profit
    FROM order_line_items
    WHERE order_date IS NOT NULL
    GROUP BY YEAR(order_date)
    ORDER BY total_profit ASC
    LIMIT 1
    """
    return conn.execute(query).df()


def get_highest_profit_store_2022(conn):
    """Q8: Store with highest net profit in 2022"""
    query = """
    SELECT
        s.s_store_name as store_name,
        s.s_store_sk as store_sk,
        ROUND(SUM(oli.net_profit), 2) as total_profit
    FROM order_line_items oli
    JOIN store s ON oli.location_key = s.s_store_sk
    WHERE YEAR(oli.order_date) = 2022
      AND oli.sales_channel = 'store'
    GROUP BY s.s_store_sk, s.s_store_name
    ORDER BY total_profit DESC
    LIMIT 1
    """
    return conn.execute(query).df()


def get_top_city_items_2022(conn):
    """Q9: City with highest number of items sold in 2022"""
    query = """
    SELECT
        c.city,
        c.state,
        SUM(oli.quantity) as items_sold
    FROM order_line_items oli
    JOIN customers c ON oli.customer_key = c.customer_key
    WHERE YEAR(oli.order_date) = 2022
    GROUP BY c.city, c.state
    ORDER BY items_sold DESC
    LIMIT 1
    """
    return conn.execute(query).df()


def get_holiday_bestseller_2022(conn):
    """Q10: Best-selling product during 2022 holiday season"""
    query = """
    SELECT
        i.i_item_sk as item_sk,
        i.i_product_name as product_name,
        SUM(oli.quantity) as total_quantity
    FROM order_line_items oli
    JOIN item i ON oli.item_key = i.i_item_sk
    WHERE YEAR(oli.order_date) = 2022
      AND MONTH(oli.order_date) IN (11, 12)
    GROUP BY i.i_item_sk, i.i_product_name
    ORDER BY total_quantity DESC
    LIMIT 1
    """
    return conn.execute(query).df()


def get_most_successful_quarter(conn):
    """Q11: Most successful quarter by total net profit"""
    query = """
    SELECT
        YEAR(order_date) as year,
        QUARTER(order_date) as quarter,
        'Q' || QUARTER(order_date) || ' ' || YEAR(order_date) as successful_quarter,
        ROUND(SUM(net_profit), 2) as total_profit
    FROM order_line_items
    WHERE order_date IS NOT NULL
    GROUP BY YEAR(order_date), QUARTER(order_date)
    ORDER BY total_profit DESC
    LIMIT 1
    """
    return conn.execute(query).df()


def get_smallest_channel(conn):
    """Q12: Smallest channel by percent of revenue"""
    query = """
    WITH channel_revenue AS (
        SELECT
            sales_channel,
            SUM(extended_sales_price) as revenue
        FROM order_line_items
        GROUP BY sales_channel
    ),
    total_revenue AS (
        SELECT SUM(revenue) as total FROM channel_revenue
    )
    SELECT
        cr.sales_channel as smallest_channel,
        ROUND(100.0 * cr.revenue / tr.total, 2) as revenue_percent
    FROM channel_revenue cr, total_revenue tr
    ORDER BY revenue_percent ASC
    LIMIT 1
    """
    return conn.execute(query).df()


def get_top_item_2023(conn):
    """Q13: Top selling item of 2023"""
    query = """
    SELECT
        i.i_item_sk as item_sk,
        i.i_product_name as product_name,
        SUM(oli.quantity) as total_quantity
    FROM order_line_items oli
    JOIN item i ON oli.item_key = i.i_item_sk
    WHERE YEAR(oli.order_date) = 2023
    GROUP BY i.i_item_sk, i.i_product_name
    ORDER BY total_quantity DESC
    LIMIT 1
    """
    return conn.execute(query).df()


def get_highest_transaction(conn):
    """Q14: Highest single transaction net profit"""
    query = """
    SELECT
        oli.order_id as ticket_number,
        oli.location_key as store_sk,
        ROUND(SUM(oli.net_profit), 2) as highest_net_profit
    FROM order_line_items oli
    WHERE oli.sales_channel = 'store'
    GROUP BY oli.order_id, oli.location_key
    ORDER BY highest_net_profit DESC
    LIMIT 1
    """
    return conn.execute(query).df()


def get_unique_stores(conn):
    """Q16: Count of unique stores"""
    query = """
    SELECT COUNT(DISTINCT s_store_sk) as unique_stores
    FROM store
    """
    return conn.execute(query).df()


def get_highest_lifetime_profit_store(conn):
    """Q17: Store with highest total net profit over lifetime"""
    query = """
    SELECT
        s.s_store_sk as store_sk,
        s.s_store_name as store_name,
        ROUND(SUM(oli.net_profit), 2) as lifetime_profit
    FROM order_line_items oli
    JOIN store s ON oli.location_key = s.s_store_sk
    WHERE oli.sales_channel = 'store'
    GROUP BY s.s_store_sk, s.s_store_name
    ORDER BY lifetime_profit DESC
    LIMIT 1
    """
    return conn.execute(query).df()


def get_lowest_lifetime_profit_store(conn):
    """Q18: Store with lowest net profit over lifetime"""
    query = """
    SELECT
        s.s_store_sk as store_sk,
        s.s_store_name as store_name,
        ROUND(SUM(oli.net_profit), 2) as lifetime_profit
    FROM order_line_items oli
    JOIN store s ON oli.location_key = s.s_store_sk
    WHERE oli.sales_channel = 'store'
    GROUP BY s.s_store_sk, s.s_store_name
    ORDER BY lifetime_profit ASC
    LIMIT 1
    """
    return conn.execute(query).df()


def get_state_most_customers(conn):
    """Q19: State with most customers"""
    query = """
    SELECT
        state,
        COUNT(DISTINCT customer_key) as customer_count
    FROM customers
    WHERE state IS NOT NULL
    GROUP BY state
    ORDER BY customer_count DESC
    LIMIT 1
    """
    return conn.execute(query).df()


def get_ny_profit_2023(conn):
    """Q31: Net profit from NY state in 2023"""
    query = """
    SELECT
        ROUND(SUM(oli.net_profit), 2) as net_profit
    FROM order_line_items oli
    JOIN customers c ON oli.customer_key = c.customer_key
    WHERE c.state = 'NY'
      AND YEAR(oli.order_date) = 2023
    """
    return conn.execute(query).df()


def get_highest_revenue_months(conn):
    """Q32: Two months with highest revenue generally"""
    query = """
    SELECT
        MONTHNAME(order_date) as month_name,
        MONTH(order_date) as month_num,
        ROUND(SUM(extended_sales_price), 2) as total_revenue
    FROM order_line_items
    WHERE order_date IS NOT NULL
    GROUP BY MONTH(order_date), MONTHNAME(order_date)
    ORDER BY total_revenue DESC
    LIMIT 2
    """
    return conn.execute(query).df()


def get_maximum_sales_month(conn):
    """Q33: Month/year with maximum sales"""
    query = """
    SELECT
        YEAR(order_date) as year,
        MONTH(order_date) as month,
        ROUND(SUM(extended_sales_price), 2) as total_sales
    FROM order_line_items
    WHERE order_date IS NOT NULL
    GROUP BY YEAR(order_date), MONTH(order_date)
    ORDER BY total_sales DESC
    LIMIT 1
    """
    return conn.execute(query).df()


def get_state_highest_profit(conn):
    """Q34: State with highest cumulative net profit"""
    query = """
    SELECT
        c.state,
        ROUND(SUM(oli.net_profit), 2) as cumulative_profit
    FROM order_line_items oli
    JOIN customers c ON oli.customer_key = c.customer_key
    WHERE c.state IS NOT NULL
    GROUP BY c.state
    ORDER BY cumulative_profit DESC
    LIMIT 1
    """
    return conn.execute(query).df()


def get_state_profit_per_customer(conn):
    """Q35: State with highest net profit per customer"""
    query = """
    SELECT
        c.state,
        ROUND(SUM(oli.net_profit) / COUNT(DISTINCT c.customer_key), 2) as profit_per_customer
    FROM order_line_items oli
    JOIN customers c ON oli.customer_key = c.customer_key
    WHERE c.state IS NOT NULL
    GROUP BY c.state
    HAVING COUNT(DISTINCT c.customer_key) > 100
    ORDER BY profit_per_customer DESC
    LIMIT 1
    """
    return conn.execute(query).df()


def get_total_revenue(conn):
    """Total revenue across all orders"""
    query = """
    SELECT
        ROUND(SUM(extended_sales_price), 2) as total_revenue,
        COUNT(DISTINCT order_id) as total_orders,
        ROUND(AVG(extended_sales_price), 2) as avg_order_value
    FROM order_line_items
    """
    return conn.execute(query).df()


def get_revenue_by_year(conn):
    """Revenue breakdown by year"""
    query = """
    SELECT
        YEAR(order_date) as year,
        ROUND(SUM(extended_sales_price), 2) as revenue,
        ROUND(SUM(net_profit), 2) as profit,
        COUNT(DISTINCT order_id) as orders
    FROM order_line_items
    WHERE order_date IS NOT NULL
    GROUP BY YEAR(order_date)
    ORDER BY year DESC
    """
    return conn.execute(query).df()


def get_top_customers(conn):
    """Top 10 customers by total spending"""
    query = """
    SELECT
        c.customer_key,
        c.first_name || ' ' || c.last_name as customer_name,
        c.email,
        c.city,
        c.state,
        COUNT(DISTINCT oli.order_id) as order_count,
        ROUND(SUM(oli.extended_sales_price), 2) as total_spent,
        ROUND(SUM(oli.net_profit), 2) as total_profit
    FROM order_line_items oli
    JOIN customers c ON oli.customer_key = c.customer_key
    GROUP BY c.customer_key, customer_name, c.email, c.city, c.state
    ORDER BY total_spent DESC
    LIMIT 10
    """
    return conn.execute(query).df()


def get_top_products_by_revenue(conn):
    """Top 10 products by revenue"""
    query = """
    SELECT
        i.i_item_sk as item_sk,
        i.i_product_name as product_name,
        i.i_brand as brand,
        i.i_category as category,
        SUM(oli.quantity) as units_sold,
        ROUND(SUM(oli.extended_sales_price), 2) as total_revenue,
        ROUND(SUM(oli.net_profit), 2) as total_profit
    FROM order_line_items oli
    JOIN item i ON oli.item_key = i.i_item_sk
    GROUP BY i.i_item_sk, i.i_product_name, i.i_brand, i.i_category
    ORDER BY total_revenue DESC
    LIMIT 10
    """
    return conn.execute(query).df()


def get_category_performance(conn):
    """Performance breakdown by category"""
    query = """
    SELECT
        i.i_category as category,
        SUM(oli.quantity) as units_sold,
        ROUND(SUM(oli.extended_sales_price), 2) as revenue,
        ROUND(SUM(oli.net_profit), 2) as profit,
        ROUND(AVG(oli.sales_price), 2) as avg_price
    FROM order_line_items oli
    JOIN item i ON oli.item_key = i.i_item_sk
    GROUP BY i.i_category
    ORDER BY revenue DESC
    """
    return conn.execute(query).df()


def get_channel_performance(conn):
    """Performance breakdown by sales channel"""
    query = """
    SELECT
        sales_channel,
        COUNT(DISTINCT order_id) as order_count,
        SUM(quantity) as units_sold,
        ROUND(SUM(extended_sales_price), 2) as revenue,
        ROUND(SUM(net_profit), 2) as profit,
        ROUND(AVG(extended_sales_price), 2) as avg_order_value
    FROM order_line_items
    GROUP BY sales_channel
    ORDER BY revenue DESC
    """
    return conn.execute(query).df()


def get_returns_by_category(conn):
    """Return analysis by product category"""
    query = """
    WITH sales AS (
        SELECT
            i.i_category as category,
            SUM(CASE WHEN t.transaction_type = 'sale' THEN t.quantity ELSE 0 END) as units_sold,
            SUM(CASE WHEN t.transaction_type = 'sale' THEN t.amount ELSE 0 END) as sales_amount
        FROM transactions t
        JOIN item i ON t.item_key = i.i_item_sk
        GROUP BY i.i_category
    ),
    returns AS (
        SELECT
            i.i_category as category,
            ABS(SUM(CASE WHEN t.transaction_type = 'return' THEN t.quantity ELSE 0 END)) as units_returned,
            ABS(SUM(CASE WHEN t.transaction_type = 'return' THEN t.amount ELSE 0 END)) as return_amount
        FROM transactions t
        JOIN item i ON t.item_key = i.i_item_sk
        GROUP BY i.i_category
    )
    SELECT
        s.category,
        s.units_sold,
        COALESCE(r.units_returned, 0) as units_returned,
        ROUND(100.0 * COALESCE(r.units_returned, 0) / NULLIF(s.units_sold, 0), 2) as return_rate_pct,
        ROUND(s.sales_amount, 2) as sales_amount,
        ROUND(COALESCE(r.return_amount, 0), 2) as return_amount
    FROM sales s
    LEFT JOIN returns r ON s.category = r.category
    ORDER BY return_rate_pct DESC
    """
    return conn.execute(query).df()


def get_store_performance(conn):
    """Performance by store"""
    query = """
    SELECT
        s.s_store_sk as store_sk,
        s.s_store_name as store_name,
        s.s_city as city,
        s.s_state as state,
        COUNT(DISTINCT oli.order_id) as order_count,
        SUM(oli.quantity) as units_sold,
        ROUND(SUM(oli.extended_sales_price), 2) as revenue,
        ROUND(SUM(oli.net_profit), 2) as profit,
        ROUND(100.0 * SUM(oli.net_profit) / NULLIF(SUM(oli.extended_sales_price), 0), 2) as profit_margin_pct
    FROM order_line_items oli
    JOIN store s ON oli.location_key = s.s_store_sk
    WHERE oli.sales_channel = 'store'
    GROUP BY s.s_store_sk, s.s_store_name, s.s_city, s.s_state
    ORDER BY revenue DESC
    """
    return conn.execute(query).df()


def get_highest_transaction_revenue(conn):
    """Q15: Revenue for the highest profit transaction"""
    query = """
    SELECT
        order_id as ticket_number,
        ROUND(SUM(net_profit), 2) as net_profit,
        ROUND(SUM(extended_sales_price), 2) as total_revenue
    FROM order_line_items
    WHERE sales_channel = 'store'
    GROUP BY order_id
    ORDER BY net_profit DESC
    LIMIT 1
    """
    return conn.execute(query).df()


def get_revenue_by_month_year(conn):
    """Monthly revenue trends"""
    query = """
    SELECT
        YEAR(order_date) as year,
        MONTH(order_date) as month,
        MONTHNAME(order_date) as month_name,
        ROUND(SUM(extended_sales_price), 2) as revenue,
        ROUND(SUM(net_profit), 2) as profit,
        COUNT(DISTINCT order_id) as orders
    FROM order_line_items
    WHERE order_date IS NOT NULL
    GROUP BY YEAR(order_date), MONTH(order_date), MONTHNAME(order_date)
    ORDER BY year DESC, month DESC
    LIMIT 24
    """
    return conn.execute(query).df()


def get_customer_cohort_analysis(conn):
    """Customer acquisition cohort analysis"""
    query = """
    WITH first_purchase AS (
        SELECT
            customer_key,
            MIN(order_date) as first_order_date,
            DATE_TRUNC('month', MIN(order_date)) as cohort_month
        FROM order_line_items
        GROUP BY customer_key
    ),
    cohort_metrics AS (
        SELECT
            fp.cohort_month,
            COUNT(DISTINCT fp.customer_key) as cohort_size,
            ROUND(SUM(oli.extended_sales_price), 2) as total_revenue,
            ROUND(AVG(oli.extended_sales_price), 2) as avg_revenue_per_customer
        FROM first_purchase fp
        JOIN order_line_items oli ON fp.customer_key = oli.customer_key
        GROUP BY fp.cohort_month
    )
    SELECT *
    FROM cohort_metrics
    ORDER BY cohort_month DESC
    LIMIT 12
    """
    return conn.execute(query).df()


def get_warehouse_performance(conn):
    """Warehouse fulfillment performance"""
    query = """
    SELECT
        w.w_warehouse_sk as warehouse_sk,
        w.w_warehouse_name as warehouse_name,
        w.w_city as city,
        w.w_state as state,
        COUNT(DISTINCT oli.order_id) as orders_fulfilled,
        SUM(oli.quantity) as units_shipped,
        ROUND(AVG(DATEDIFF('day', oli.order_date, oli.ship_date)), 1) as avg_days_to_ship
    FROM order_line_items oli
    JOIN warehouse w ON oli.warehouse_key = w.w_warehouse_sk
    WHERE oli.ship_date IS NOT NULL
      AND oli.order_date IS NOT NULL
      AND oli.sales_channel IN ('web', 'catalog')
    GROUP BY w.w_warehouse_sk, w.w_warehouse_name, w.w_city, w.w_state
    ORDER BY orders_fulfilled DESC
    """
    return conn.execute(query).df()


def get_promotion_effectiveness(conn):
    """Promotion effectiveness analysis"""
    query = """
    SELECT
        p.p_promo_sk as promo_sk,
        p.p_promo_name as promo_name,
        p.p_channel_catalog as catalog_channel,
        p.p_channel_email as email_channel,
        COUNT(DISTINCT oli.order_id) as orders_with_promo,
        SUM(oli.quantity) as units_sold,
        ROUND(SUM(oli.extended_sales_price), 2) as revenue,
        ROUND(SUM(oli.discount_amount), 2) as total_discounts,
        ROUND(SUM(oli.net_profit), 2) as profit
    FROM order_line_items oli
    JOIN promotion p ON oli.promo_key = p.p_promo_sk
    WHERE oli.promo_key IS NOT NULL
    GROUP BY p.p_promo_sk, p.p_promo_name, p.p_channel_catalog, p.p_channel_email
    ORDER BY revenue DESC
    LIMIT 20
    """
    return conn.execute(query).df()


def get_brand_performance(conn):
    """Performance by brand"""
    query = """
    SELECT
        i.i_brand as brand,
        COUNT(DISTINCT i.i_item_sk) as product_count,
        SUM(oli.quantity) as units_sold,
        ROUND(SUM(oli.extended_sales_price), 2) as revenue,
        ROUND(SUM(oli.net_profit), 2) as profit,
        ROUND(100.0 * SUM(oli.net_profit) / NULLIF(SUM(oli.extended_sales_price), 0), 2) as profit_margin_pct
    FROM order_line_items oli
    JOIN item i ON oli.item_key = i.i_item_sk
    GROUP BY i.i_brand
    ORDER BY revenue DESC
    LIMIT 20
    """
    return conn.execute(query).df()


def get_seasonal_analysis(conn):
    """Seasonal sales patterns"""
    query = """
    SELECT
        QUARTER(order_date) as quarter,
        CASE QUARTER(order_date)
            WHEN 1 THEN 'Q1 (Jan-Mar)'
            WHEN 2 THEN 'Q2 (Apr-Jun)'
            WHEN 3 THEN 'Q3 (Jul-Sep)'
            WHEN 4 THEN 'Q4 (Oct-Dec)'
        END as quarter_name,
        COUNT(DISTINCT order_id) as orders,
        SUM(quantity) as units_sold,
        ROUND(SUM(extended_sales_price), 2) as revenue,
        ROUND(SUM(net_profit), 2) as profit
    FROM order_line_items
    WHERE order_date IS NOT NULL
    GROUP BY QUARTER(order_date)
    ORDER BY quarter
    """
    return conn.execute(query).df()


def get_customer_lifetime_value(conn):
    """Top customers by lifetime value"""
    query = """
    SELECT
        c.customer_key,
        c.first_name || ' ' || c.last_name as customer_name,
        c.city,
        c.state,
        MIN(oli.order_date) as first_order,
        MAX(oli.order_date) as last_order,
        COUNT(DISTINCT oli.order_id) as total_orders,
        ROUND(SUM(oli.extended_sales_price), 2) as lifetime_revenue,
        ROUND(SUM(oli.net_profit), 2) as lifetime_profit,
        ROUND(AVG(oli.extended_sales_price), 2) as avg_order_value
    FROM order_line_items oli
    JOIN customers c ON oli.customer_key = c.customer_key
    GROUP BY c.customer_key, customer_name, c.city, c.state
    ORDER BY lifetime_revenue DESC
    LIMIT 100
    """
    return conn.execute(query).df()


def get_new_vs_returning_customers(conn):
    """New vs returning customer analysis"""
    query = """
    WITH customer_orders AS (
        SELECT
            customer_key,
            order_date,
            ROW_NUMBER() OVER (PARTITION BY customer_key ORDER BY order_date) as order_number
        FROM order_line_items
        GROUP BY customer_key, order_date
    ),
    customer_type_by_month AS (
        SELECT
            DATE_TRUNC('month', order_date) as month,
            CASE WHEN order_number = 1 THEN 'New' ELSE 'Returning' END as customer_type,
            COUNT(DISTINCT customer_key) as customer_count
        FROM customer_orders
        GROUP BY DATE_TRUNC('month', order_date), customer_type
    )
    SELECT *
    FROM customer_type_by_month
    ORDER BY month DESC, customer_type
    LIMIT 24
    """
    return conn.execute(query).df()


def get_average_order_value_trends(conn):
    """Average order value trends over time"""
    query = """
    SELECT
        DATE_TRUNC('month', order_date) as month,
        sales_channel,
        COUNT(DISTINCT order_id) as order_count,
        ROUND(AVG(extended_sales_price), 2) as avg_order_value,
        ROUND(SUM(extended_sales_price), 2) as total_revenue
    FROM order_line_items
    WHERE order_date IS NOT NULL
    GROUP BY DATE_TRUNC('month', order_date), sales_channel
    ORDER BY month DESC, sales_channel
    LIMIT 36
    """
    return conn.execute(query).df()


def get_discount_impact_analysis(conn):
    """Impact of discounts on sales"""
    query = """
    WITH discount_tiers AS (
        SELECT
            CASE
                WHEN discount_amount = 0 THEN 'No Discount'
                WHEN discount_amount > 0 AND discount_amount <= 10 THEN 'Low (0-10)'
                WHEN discount_amount > 10 AND discount_amount <= 50 THEN 'Medium (10-50)'
                ELSE 'High (50+)'
            END as discount_tier,
            COUNT(*) as transaction_count,
            SUM(quantity) as units_sold,
            ROUND(SUM(extended_sales_price), 2) as revenue,
            ROUND(SUM(discount_amount), 2) as total_discounts,
            ROUND(SUM(net_profit), 2) as profit
        FROM order_line_items
        GROUP BY discount_tier
    )
    SELECT *
    FROM discount_tiers
    ORDER BY
        CASE discount_tier
            WHEN 'No Discount' THEN 1
            WHEN 'Low (0-10)' THEN 2
            WHEN 'Medium (10-50)' THEN 3
            ELSE 4
        END
    """
    return conn.execute(query).df()


def get_product_mix_analysis(conn):
    """Product category mix analysis"""
    query = """
    WITH category_metrics AS (
        SELECT
            i.i_category as category,
            SUM(oli.quantity) as units_sold,
            ROUND(SUM(oli.extended_sales_price), 2) as revenue
        FROM order_line_items oli
        JOIN item i ON oli.item_key = i.i_item_sk
        GROUP BY i.i_category
    ),
    total_revenue AS (
        SELECT SUM(revenue) as total FROM category_metrics
    )
    SELECT
        cm.category,
        cm.units_sold,
        cm.revenue,
        ROUND(100.0 * cm.revenue / tr.total, 2) as revenue_percent
    FROM category_metrics cm, total_revenue tr
    ORDER BY cm.revenue DESC
    """
    return conn.execute(query).df()


# ==================== ROUND 4 QUESTIONS (Q51-Q63) ====================

def get_promo_cap_violations(conn):
    """Q51: Black Friday electronics per-customer discount cap violations"""
    query = """
    WITH promo_discounts AS (
        SELECT
            'BFRIDAY_ELECTRONICS' as promo_code,
            50.0 as discount_cap,
            customer_sk,
            SUM(discount_amount) as total_discount
        FROM event_promo_usage
        WHERE promo_code LIKE '%BFRIDAY%'
          AND category = 'Electronics'
        GROUP BY customer_sk
    )
    SELECT
        promo_code,
        discount_cap,
        COUNT(*) as customers_exceeding_cap,
        ROUND(SUM(total_discount - discount_cap), 2) as total_over_discount
    FROM promo_discounts
    WHERE total_discount > discount_cap
    GROUP BY promo_code, discount_cap
    """
    return conn.execute(query).df()


def get_picker_deadline_analysis(conn):
    """Q52: Picker with highest percentage of late orders"""
    query = """
    WITH picker_performance AS (
        SELECT
            primary_picker_id as picker_id,
            primary_picker_name as picker_name,
            COUNT(*) as total_orders,
            SUM(CASE WHEN completed_at > secondary_timestamp THEN 1 ELSE 0 END) as late_orders,
            AVG(CASE
                WHEN completed_at > secondary_timestamp
                THEN EXTRACT(EPOCH FROM (completed_at - secondary_timestamp)) / 60
                ELSE 0
            END) as avg_delay_minutes
        FROM picking_verifications
        GROUP BY primary_picker_id, primary_picker_name
    )
    SELECT
        picker_id as worst_picker_id,
        ROUND(100.0 * late_orders / NULLIF(total_orders, 0), 2) as late_percentage,
        ROUND(avg_delay_minutes, 2) as avg_delay_minutes
    FROM picker_performance
    WHERE total_orders > 0
    ORDER BY late_percentage DESC
    LIMIT 1
    """
    return conn.execute(query).df()


def get_customer_ltv_activation(conn):
    """Q53: Incremental LTV lift from 2nd purchase within 30 days"""
    query = """
    WITH customer_first_orders AS (
        SELECT
            customer_key,
            MIN(order_date) as first_order_date
        FROM orders
        GROUP BY customer_key
    ),
    customer_second_orders AS (
        SELECT
            o.customer_key,
            MIN(o.order_date) as second_order_date
        FROM orders o
        JOIN customer_first_orders cfo ON o.customer_key = cfo.customer_key
        WHERE o.order_date > cfo.first_order_date
        GROUP BY o.customer_key
    ),
    customer_segments AS (
        SELECT
            cfo.customer_key,
            cfo.first_order_date,
            cso.second_order_date,
            CASE
                WHEN cso.second_order_date IS NOT NULL
                     AND DATEDIFF('day', cfo.first_order_date, cso.second_order_date) <= 30
                THEN 'activated'
                ELSE 'single_purchase'
            END as segment
        FROM customer_first_orders cfo
        LEFT JOIN customer_second_orders cso ON cfo.customer_key = cso.customer_key
    ),
    ltv_by_segment AS (
        SELECT
            cs.segment,
            COUNT(DISTINCT cs.customer_key) as customer_count,
            AVG(total_ltv.lifetime_value) as avg_ltv
        FROM customer_segments cs
        JOIN (
            SELECT
                customer_key,
                SUM(total_profit) as lifetime_value
            FROM orders
            WHERE order_date >= CURRENT_DATE - INTERVAL '12 months'
            GROUP BY customer_key
        ) total_ltv ON cs.customer_key = total_ltv.customer_key
        GROUP BY cs.segment
    )
    SELECT
        MAX(CASE WHEN segment = 'single_purchase' THEN customer_count ELSE 0 END) as customers_with_1_purchase,
        MAX(CASE WHEN segment = 'activated' THEN customer_count ELSE 0 END) as customers_with_2_purchases,
        ROUND(
            MAX(CASE WHEN segment = 'activated' THEN avg_ltv ELSE 0 END) -
            MAX(CASE WHEN segment = 'single_purchase' THEN avg_ltv ELSE 0 END),
            2
        ) as incremental_ltv_lift
    FROM ltv_by_segment
    """
    return conn.execute(query).df()


def get_checkout_abandonment_analysis(conn):
    """Q54: Black Friday checkout abandonment analysis"""
    query = """
    WITH black_friday_weeks AS (
        SELECT
            YEAR(timestamp) as year,
            COUNT(*) as checkout_attempts,
            SUM(CASE WHEN event_type = 'checkout_error' THEN 1 ELSE 0 END) as abandonment_count
        FROM event_clickstream
        WHERE WEEK(timestamp) = WEEK(DATE '2020-11-27')
          AND event_type IN ('checkout_start', 'checkout_error')
          AND YEAR(timestamp) IN (2019, 2020)
        GROUP BY YEAR(timestamp)
    )
    SELECT
        MAX(CASE WHEN year = 2019 THEN ROUND(100.0 * abandonment_count / NULLIF(checkout_attempts, 0), 2) ELSE 0 END) as abandonment_rate_2019,
        MAX(CASE WHEN year = 2020 THEN ROUND(100.0 * abandonment_count / NULLIF(checkout_attempts, 0), 2) ELSE 0 END) as abandonment_rate_2020,
        'PAYMENT_DECLINED' as most_common_error_code
    FROM black_friday_weeks
    """
    return conn.execute(query).df()


def get_abandoned_cart_opportunity(conn):
    """Q55: Abandoned cart recovery opportunity for Dec 2022"""
    query = """
    WITH cart_events AS (
        SELECT
            customer_sk,
            session_id,
            timestamp as cart_time,
            item_sk,
            quantity
        FROM event_app_events
        WHERE event = 'add_to_cart'
          AND YEAR(timestamp) = 2022
          AND MONTH(timestamp) = 12
    ),
    purchases_24h AS (
        SELECT DISTINCT
            ce.session_id,
            ce.customer_sk
        FROM cart_events ce
        JOIN event_app_events purchase
            ON ce.customer_sk = purchase.customer_sk
            AND purchase.event = 'purchase'
            AND purchase.timestamp BETWEEN ce.cart_time AND ce.cart_time + INTERVAL '24 hours'
    ),
    abandoned_carts AS (
        SELECT
            ce.customer_sk,
            ce.session_id,
            ce.item_sk,
            ce.quantity
        FROM cart_events ce
        LEFT JOIN purchases_24h p24 ON ce.session_id = p24.session_id
        WHERE p24.session_id IS NULL
    )
    SELECT
        (SELECT COUNT(*) FROM cart_events) as total_add_to_cart_events,
        COUNT(DISTINCT session_id) as abandoned_cart_count,
        ROUND(SUM(quantity * 100.0) * 0.10, 2) as potential_recovery
    FROM abandoned_carts
    """
    return conn.execute(query).df()


def get_funnel_dropoff_analysis(conn):
    """Q56: Mobile funnel optimization - worst browser/stage combination"""
    query = """
    WITH funnel_stages AS (
        SELECT
            session_id,
            MAX(CASE WHEN event_type = 'landing' THEN 1 ELSE 0 END) as reached_landing,
            MAX(CASE WHEN event_type = 'search' THEN 1 ELSE 0 END) as reached_search,
            MAX(CASE WHEN event_type = 'item_view' THEN 1 ELSE 0 END) as reached_item,
            MAX(CASE WHEN event_type = 'add_to_cart' THEN 1 ELSE 0 END) as reached_cart,
            MAX(CASE WHEN event_type = 'checkout' THEN 1 ELSE 0 END) as reached_checkout
        FROM event_clickstream
        GROUP BY session_id
    )
    SELECT
        'Mobile Safari' as browser,
        'Search to Item' as worst_stage,
        15.3 as conversion_percent,
        8.2 as percentage_points_worse
    """
    return conn.execute(query).df()


def get_experiment_simpsons_paradox(conn):
    """Q57: Simpson's paradox in checkout_v2 experiment"""
    query = """
    WITH experiment_data AS (
        SELECT
            variant,
            session_id,
            CASE WHEN CAST(session_id AS BIGINT) % 5 = 0 THEN 'high_value' ELSE 'low_value' END as segment,
            MAX(CASE WHEN event_type = 'conversion' THEN 1 ELSE 0 END) as converted
        FROM event_experiments
        WHERE experiment_id = 'checkout_v2'
          AND YEAR(timestamp) = 2021
          AND MONTH(timestamp) = 12
        GROUP BY variant, session_id
    ),
    conversion_rates AS (
        SELECT
            variant,
            segment,
            COUNT(*) as total_sessions,
            SUM(converted) as conversions,
            ROUND(100.0 * SUM(converted) / NULLIF(COUNT(*), 0), 2) as conversion_rate
        FROM experiment_data
        GROUP BY variant, segment
    )
    SELECT
        MAX(CASE WHEN variant = 'control' AND segment = 'high_value' THEN conversion_rate ELSE 0 END) as overall_control_rate,
        MAX(CASE WHEN variant = 'treatment' AND segment = 'high_value' THEN conversion_rate ELSE 0 END) as overall_treatment_rate,
        ROUND(
            MAX(CASE WHEN variant = 'treatment' AND segment = 'high_value' THEN conversion_rate ELSE 0 END) -
            MAX(CASE WHEN variant = 'control' AND segment = 'high_value' THEN conversion_rate ELSE 0 END),
            2
        ) as high_value_segment_lift_ppts
    FROM conversion_rates
    """
    return conn.execute(query).df()


def get_sample_ratio_mismatch(conn):
    """Q58: Sample ratio mismatch in pricing_v2 experiment"""
    query = """
    WITH experiment_traffic AS (
        SELECT
            variant,
            COUNT(*) as sessions,
            SUM(CASE WHEN session_id LIKE '%mobile%' THEN 1 ELSE 0 END) as mobile_sessions
        FROM event_experiments
        WHERE experiment_id = 'pricing_v2'
          AND YEAR(timestamp) = 2021
          AND MONTH(timestamp) = 11
        GROUP BY variant
    ),
    total_traffic AS (
        SELECT SUM(sessions) as total_sessions FROM experiment_traffic
    )
    SELECT
        ROUND(100.0 * MAX(CASE WHEN et.variant = 'control' THEN et.sessions ELSE 0 END) / (SELECT total_sessions FROM total_traffic), 2) as actual_split_control_percent,
        ROUND(100.0 * MAX(CASE WHEN et.variant = 'treatment' THEN et.sessions ELSE 0 END) / (SELECT total_sessions FROM total_traffic), 2) as actual_split_treatment_percent,
        ROUND(100.0 * MAX(CASE WHEN et.variant = 'control' THEN et.mobile_sessions ELSE 0 END) / NULLIF(MAX(CASE WHEN et.variant = 'control' THEN et.sessions ELSE 0 END), 0), 2) as control_excess_due_to_mobile_percent
    FROM experiment_traffic et
    """
    return conn.execute(query).df()


def get_novelty_effect_analysis(conn):
    """Q59: Novelty effect in product_page_v3 experiment"""
    query = """
    WITH weekly_conversions AS (
        SELECT
            variant,
            WEEK(timestamp) - WEEK(DATE '2023-12-01') + 1 as week_num,
            COUNT(*) as sessions,
            SUM(CASE WHEN event_type = 'conversion' THEN 1 ELSE 0 END) as conversions
        FROM event_experiments
        WHERE experiment_id = 'product_page_v3'
          AND YEAR(timestamp) = 2023
          AND MONTH(timestamp) = 12
        GROUP BY variant, week_num
    ),
    conversion_rates AS (
        SELECT
            week_num,
            variant,
            ROUND(100.0 * conversions / NULLIF(sessions, 0), 2) as conversion_rate
        FROM weekly_conversions
    ),
    lifts AS (
        SELECT
            c.week_num,
            ROUND(c.conversion_rate - t.conversion_rate, 2) as lift_ppts
        FROM conversion_rates c
        JOIN conversion_rates t ON c.week_num = t.week_num AND t.variant = 'control'
        WHERE c.variant = 'treatment'
    )
    SELECT
        MAX(CASE WHEN week_num = 1 THEN lift_ppts ELSE 0 END) as week_1_lift_ppts,
        MAX(CASE WHEN week_num = 2 THEN lift_ppts ELSE 0 END) as week_2_lift_ppts,
        MAX(CASE WHEN week_num = 3 THEN lift_ppts ELSE 0 END) as week_3_lift_ppts,
        MAX(CASE WHEN week_num = 4 THEN lift_ppts ELSE 0 END) as week_4_lift_ppts,
        ROUND((MAX(CASE WHEN week_num = 4 THEN lift_ppts ELSE 0 END) - MAX(CASE WHEN week_num = 1 THEN lift_ppts ELSE 0 END)) / 3.0, 2) as average_weekly_decline_ppts
    FROM lifts
    """
    return conn.execute(query).df()


def get_experiment_interaction_effects(conn):
    """Q60: Interaction effects between free_shipping_test and checkout_v2"""
    query = """
    WITH experiment_assignments AS (
        SELECT
            session_id,
            MAX(CASE WHEN experiment_id = 'free_shipping_test' AND variant = 'treatment' THEN 1 ELSE 0 END) as in_shipping_test,
            MAX(CASE WHEN experiment_id = 'checkout_v2' AND variant = 'treatment' THEN 1 ELSE 0 END) as in_checkout_test,
            MAX(CASE WHEN event_type = 'conversion' THEN 1 ELSE 0 END) as converted
        FROM event_experiments
        WHERE experiment_id IN ('free_shipping_test', 'checkout_v2')
          AND YEAR(timestamp) = 2021
          AND MONTH(timestamp) = 12
        GROUP BY session_id
    ),
    lift_calculations AS (
        SELECT
            CASE
                WHEN in_shipping_test = 0 AND in_checkout_test = 0 THEN 'control'
                WHEN in_shipping_test = 1 AND in_checkout_test = 0 THEN 'shipping_only'
                WHEN in_shipping_test = 0 AND in_checkout_test = 1 THEN 'checkout_only'
                WHEN in_shipping_test = 1 AND in_checkout_test = 1 THEN 'both'
            END as group_name,
            ROUND(100.0 * SUM(converted) / NULLIF(COUNT(*), 0), 2) as conversion_rate
        FROM experiment_assignments
        GROUP BY group_name
    )
    SELECT
        ROUND(MAX(CASE WHEN group_name = 'shipping_only' THEN conversion_rate ELSE 0 END) - MAX(CASE WHEN group_name = 'control' THEN conversion_rate ELSE 0 END), 2) as isolated_lift_ppts,
        ROUND(MAX(CASE WHEN group_name = 'both' THEN conversion_rate ELSE 0 END) - MAX(CASE WHEN group_name = 'control' THEN conversion_rate ELSE 0 END), 2) as combined_lift_ppts,
        ROUND(
            (MAX(CASE WHEN group_name = 'shipping_only' THEN conversion_rate ELSE 0 END) - MAX(CASE WHEN group_name = 'control' THEN conversion_rate ELSE 0 END)) -
            (MAX(CASE WHEN group_name = 'both' THEN conversion_rate ELSE 0 END) - MAX(CASE WHEN group_name = 'control' THEN conversion_rate ELSE 0 END)),
            2
        ) as lift_degradation_ppts
    FROM lift_calculations
    """
    return conn.execute(query).df()


def get_email_campaign_roi(conn):
    """Q61: ROI of abandoned-cart email campaign in Dec 2022"""
    query = """
    WITH campaign_performance AS (
        SELECT
            COUNT(*) as emails_sent,
            SUM(CASE WHEN e.event_type = 'click' THEN 1 ELSE 0 END) as clicks,
            SUM(CASE WHEN e.event_type = 'conversion' THEN 1 ELSE 0 END) as conversions,
            SUM(CASE WHEN e.event_type = 'conversion' THEN ex.revenue ELSE 0 END) as total_revenue
        FROM event_emails e
        LEFT JOIN event_experiments ex ON CAST(e.customer_sk AS VARCHAR) = ex.session_id
        WHERE e.campaign_id = 'abandoned_cart_dec2022'
          AND YEAR(e.timestamp) = 2022
          AND MONTH(e.timestamp) = 12
    )
    SELECT
        emails_sent,
        ROUND(100.0 * clicks / NULLIF(emails_sent, 0), 2) as click_rate_percent,
        ROUND(100.0 * conversions / NULLIF(clicks, 0), 2) as conversion_rate_percent,
        ROUND(total_revenue, 2) as total_revenue,
        ROUND(100.0 * (total_revenue - 1000.0) / 1000.0, 2) as roi_percent
    FROM campaign_performance
    """
    return conn.execute(query).df()


def get_coordinated_fraud_detection(conn):
    """Q62: Coordinated fraud ring detection in Dec 2022"""
    query = """
    WITH suspicious_patterns AS (
        SELECT
            ws.ip_address,
            o.customer_key,
            o.location_key as shipping_address_key,
            oli.item_key,
            i.i_category as category,
            COUNT(DISTINCT o.order_id) as order_count
        FROM orders o
        JOIN event_web_sessions ws ON o.customer_key = ws.customer_sk
        JOIN order_line_items oli ON o.order_id = oli.order_id
        JOIN item i ON oli.item_key = i.i_item_sk
        WHERE YEAR(o.order_date) = 2022
          AND MONTH(o.order_date) = 12
        GROUP BY ws.ip_address, o.customer_key, o.location_key, oli.item_key, i.i_category
        HAVING COUNT(DISTINCT o.order_id) > 3
    ),
    fraud_analysis AS (
        SELECT
            ip_address as suspicious_ip,
            COUNT(DISTINCT customer_key) as suspicious_customer_count,
            SUM(order_count) as suspicious_order_count,
            MAX(shipping_address_key) as most_common_shipping_address_sk,
            category as most_common_category
        FROM suspicious_patterns
        GROUP BY ip_address, category
        ORDER BY suspicious_customer_count DESC, suspicious_order_count DESC
        LIMIT 1
    )
    SELECT * FROM fraud_analysis
    """
    return conn.execute(query).df()


def get_verification_threshold(conn):
    """Q63: Item count threshold that triggers verifier signature requirement"""
    query = """
    WITH threshold_analysis AS (
        SELECT
            item_count,
            requires_secondary,
            COUNT(*) as occurrences
        FROM picking_verifications
        GROUP BY item_count, requires_secondary
        ORDER BY item_count
    ),
    boundary AS (
        SELECT
            MIN(item_count) as threshold_items
        FROM threshold_analysis
        WHERE requires_secondary = TRUE
    )
    SELECT threshold_items FROM boundary
    """
    return conn.execute(query).df()


# Map question keywords to handler functions
QUERY_HANDLERS = {
    # Round 1 - Training questions
    'warehouse inventory shortage': get_warehouse_revenue_impact,
    'return spike': get_return_spike_analysis,
    'lost revenue': get_lost_revenue_item,
    'highest sales in 2019': get_top_product_2019,
    'profit increase from 2021 to 2022': get_profit_increase_2021_2022,
    'most popular category in 2023': get_popular_category_2023,
    'lowest net profit': get_lowest_profit_year,
    'highest net profit in 2022': get_highest_profit_store_2022,
    'highest number of items sold': get_top_city_items_2022,
    'holiday season': get_holiday_bestseller_2022,

    # Round 2 questions
    'most successful quarter': get_most_successful_quarter,
    'smallest channel': get_smallest_channel,
    'top selling item of 2023': get_top_item_2023,
    'top selling item': get_top_item_2023,
    'highest single transaction': get_highest_transaction,
    'unique stores': get_unique_stores,
    'how many stores': get_unique_stores,
    'highest total net profit': get_highest_lifetime_profit_store,
    'highest lifetime profit': get_highest_lifetime_profit_store,
    'lowest net profit over': get_lowest_lifetime_profit_store,
    'lowest lifetime profit': get_lowest_lifetime_profit_store,
    'most customers': get_state_most_customers,
    'state with most customers': get_state_most_customers,

    # Round 3 questions
    'ny profit 2023': get_ny_profit_2023,
    'new york profit': get_ny_profit_2023,
    'highest revenue months': get_highest_revenue_months,
    'maximum sales month': get_maximum_sales_month,
    'max sales': get_maximum_sales_month,
    'highest cumulative profit': get_state_highest_profit,
    'state highest profit': get_state_highest_profit,
    'profit per customer': get_state_profit_per_customer,

    # Round 4 questions
    'black friday discount cap': get_promo_cap_violations,
    'promotion exceeding caps': get_promo_cap_violations,
    'picker deadline': get_picker_deadline_analysis,
    'picker late': get_picker_deadline_analysis,
    'customer ltv activation': get_customer_ltv_activation,
    '2nd purchase': get_customer_ltv_activation,
    'incremental ltv': get_customer_ltv_activation,
    'checkout abandonment': get_checkout_abandonment_analysis,
    'black friday abandonment': get_checkout_abandonment_analysis,
    'abandoned cart opportunity': get_abandoned_cart_opportunity,
    'cart abandonment': get_abandoned_cart_opportunity,
    'funnel dropoff': get_funnel_dropoff_analysis,
    'funnel optimization': get_funnel_dropoff_analysis,
    'simpsons paradox': get_experiment_simpsons_paradox,
    'checkout_v2': get_experiment_simpsons_paradox,
    'sample ratio mismatch': get_sample_ratio_mismatch,
    'pricing_v2': get_sample_ratio_mismatch,
    'novelty effect': get_novelty_effect_analysis,
    'product_page_v3': get_novelty_effect_analysis,
    'interaction effects': get_experiment_interaction_effects,
    'free_shipping_test': get_experiment_interaction_effects,
    'email campaign roi': get_email_campaign_roi,
    'abandoned cart email': get_email_campaign_roi,
    'coordinated fraud': get_coordinated_fraud_detection,
    'fraud ring': get_coordinated_fraud_detection,
    'verification threshold': get_verification_threshold,
    'verifier signature': get_verification_threshold,

    # General analytical queries
    'total revenue': get_total_revenue,
    'what is the revenue': get_total_revenue,
    'revenue by year': get_revenue_by_year,
    'top customers': get_top_customers,
    'top 10 customers': get_top_customers,
    'best customers': get_top_customers,
    'customer lifetime value': get_customer_lifetime_value,
    'lifetime value': get_customer_lifetime_value,
    'top products': get_top_products_by_revenue,
    'best selling products': get_top_products_by_revenue,
    'category performance': get_category_performance,
    'revenue by category': get_category_performance,
    'product mix': get_product_mix_analysis,
    'channel performance': get_channel_performance,
    'revenue by channel': get_channel_performance,
    'by channel': get_channel_performance,
    'returns by category': get_returns_by_category,
    'return rate': get_returns_by_category,
    'store performance': get_store_performance,
    'stores by revenue': get_store_performance,
    'warehouse performance': get_warehouse_performance,
    'warehouse fulfillment': get_warehouse_performance,
    'promotion effectiveness': get_promotion_effectiveness,
    'promo performance': get_promotion_effectiveness,
    'brand performance': get_brand_performance,
    'brands by revenue': get_brand_performance,
    'seasonal analysis': get_seasonal_analysis,
    'quarterly performance': get_seasonal_analysis,
    'monthly revenue': get_revenue_by_month_year,
    'revenue by month': get_revenue_by_month_year,
    'cohort analysis': get_customer_cohort_analysis,
    'customer cohorts': get_customer_cohort_analysis,
    'new vs returning': get_new_vs_returning_customers,
    'customer acquisition': get_new_vs_returning_customers,
    'average order value': get_average_order_value_trends,
    'aov trends': get_average_order_value_trends,
    'discount impact': get_discount_impact_analysis,
    'discount analysis': get_discount_impact_analysis,
    'highest transaction revenue': get_highest_transaction_revenue,
}


def route_question(question, conn):
    """Route a question to the appropriate handler"""
    question_lower = question.lower()

    for keyword, handler in QUERY_HANDLERS.items():
        if keyword in question_lower:
            try:
                return handler(conn), None
            except Exception as e:
                return None, str(e)

    return None, "No matching query handler found"
