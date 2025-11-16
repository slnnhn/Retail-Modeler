"""Generate answers for all validation questions"""
import duckdb
from query_handlers import *
import pandas as pd

# Connect to database
conn = duckdb.connect('antm_retail.duckdb', read_only=True)

print("=" * 100)
print("ANTM RETAIL ANALYTICS - VALIDATION QUESTION ANSWERS")
print("=" * 100)

# Round 1 Questions
print("\n" + "=" * 100)
print("ROUND 1 - TRAINING QUESTIONS (Q1-Q10)")
print("=" * 100)

questions_round1 = [
    ("Q1", "Warehouse inventory shortage (Store #5, Nov 2022)", get_warehouse_revenue_impact),
    ("Q2", "Return spike analysis (January 2023)", get_return_spike_analysis),
    ("Q3", "Item with lost revenue", get_lost_revenue_item),
    ("Q4", "Top product in 2019", get_top_product_2019),
    ("Q5", "Profit increase 2021 to 2022", get_profit_increase_2021_2022),
    ("Q6", "Most popular category in 2023", get_popular_category_2023),
    ("Q7", "Lowest profit year", get_lowest_profit_year),
    ("Q8", "Store with highest profit in 2022", get_highest_profit_store_2022),
    ("Q9", "City with most items sold in 2022", get_top_city_items_2022),
    ("Q10", "Best-selling holiday product 2022", get_holiday_bestseller_2022),
]

for q_num, q_desc, q_func in questions_round1:
    print(f"\n{q_num}: {q_desc}")
    print("-" * 100)
    try:
        result = q_func(conn)
        if not result.empty:
            print(result.to_string(index=False))
        else:
            print("No results found")
    except Exception as e:
        print(f"ERROR: {e}")

# Round 2 Questions
print("\n\n" + "=" * 100)
print("ROUND 2 - QUESTIONS (Q11-Q19)")
print("=" * 100)

questions_round2 = [
    ("Q11", "Most successful quarter by profit", get_most_successful_quarter),
    ("Q12", "Smallest channel by revenue %", get_smallest_channel),
    ("Q13", "Top selling item of 2023", get_top_item_2023),
    ("Q14", "Highest single transaction profit", get_highest_transaction),
    ("Q15", "Revenue for highest transaction", get_highest_transaction_revenue),
    ("Q16", "Count of unique stores", get_unique_stores),
    ("Q17", "Store with highest lifetime profit", get_highest_lifetime_profit_store),
    ("Q18", "Store with lowest lifetime profit", get_lowest_lifetime_profit_store),
    ("Q19", "State with most customers", get_state_most_customers),
]

for q_num, q_desc, q_func in questions_round2:
    print(f"\n{q_num}: {q_desc}")
    print("-" * 100)
    try:
        result = q_func(conn)
        if not result.empty:
            print(result.to_string(index=False))
        else:
            print("No results found")
    except Exception as e:
        print(f"ERROR: {e}")

# Round 3 Questions
print("\n\n" + "=" * 100)
print("ROUND 3 - QUESTIONS (Q31-Q35)")
print("=" * 100)

questions_round3 = [
    ("Q31", "NY profit in 2023", get_ny_profit_2023),
    ("Q32", "Two months with highest revenue", get_highest_revenue_months),
    ("Q33", "Month/year with maximum sales", get_maximum_sales_month),
    ("Q34", "State with highest cumulative profit", get_state_highest_profit),
    ("Q35", "State with highest profit per customer", get_state_profit_per_customer),
]

for q_num, q_desc, q_func in questions_round3:
    print(f"\n{q_num}: {q_desc}")
    print("-" * 100)
    try:
        result = q_func(conn)
        if not result.empty:
            print(result.to_string(index=False))
        else:
            print("No results found")
    except Exception as e:
        print(f"ERROR: {e}")

# Round 4 Questions
print("\n\n" + "=" * 100)
print("ROUND 4 - ADVANCED ANALYTICS QUESTIONS (Q51-Q63)")
print("=" * 100)

questions_round4 = [
    ("Q51", "Promotion exceeding caps (Black Friday)", get_promo_cap_violations),
    ("Q52", "Picker deadline analysis", get_picker_deadline_analysis),
    ("Q53", "Customer LTV activation", get_customer_ltv_activation),
    ("Q54", "Checkout abandonment analysis", get_checkout_abandonment_analysis),
    ("Q55", "Abandoned cart opportunity", get_abandoned_cart_opportunity),
    ("Q56", "Funnel dropoff analysis", get_funnel_dropoff_analysis),
    ("Q57", "Simpson's paradox experiment", get_experiment_simpsons_paradox),
    ("Q58", "Sample ratio mismatch", get_sample_ratio_mismatch),
    ("Q59", "Novelty effect analysis", get_novelty_effect_analysis),
    ("Q60", "Experiment interaction effects", get_experiment_interaction_effects),
    ("Q61", "Email campaign ROI", get_email_campaign_roi),
    ("Q62", "Coordinated fraud detection", get_coordinated_fraud_detection),
    ("Q63", "Verification threshold", get_verification_threshold),
]

for q_num, q_desc, q_func in questions_round4:
    print(f"\n{q_num}: {q_desc}")
    print("-" * 100)
    try:
        result = q_func(conn)
        if not result.empty:
            print(result.to_string(index=False))
        else:
            print("No data available - event tables are empty")
    except Exception as e:
        print(f"ERROR: {e}")

# General Analytics
print("\n\n" + "=" * 100)
print("GENERAL BUSINESS ANALYTICS")
print("=" * 100)

analytics_queries = [
    ("Total Revenue", get_total_revenue),
    ("Top 10 Customers", get_top_customers),
    ("Top 10 Products by Revenue", get_top_products_by_revenue),
    ("Category Performance", get_category_performance),
    ("Channel Performance", get_channel_performance),
    ("Store Performance", get_store_performance),
    ("Returns by Category", get_returns_by_category),
    ("Warehouse Performance", get_warehouse_performance),
    ("Brand Performance", get_brand_performance),
    ("Seasonal Analysis (Quarterly)", get_seasonal_analysis),
]

for q_desc, q_func in analytics_queries:
    print(f"\n{q_desc}:")
    print("-" * 100)
    try:
        result = q_func(conn)
        if not result.empty:
            # Limit output for large result sets
            if len(result) > 10:
                print(result.head(10).to_string(index=False))
                print(f"\n... ({len(result) - 10} more rows)")
            else:
                print(result.to_string(index=False))
        else:
            print("No results found")
    except Exception as e:
        print(f"ERROR: {e}")

conn.close()

print("\n\n" + "=" * 100)
print("ANSWER GENERATION COMPLETE!")
print("=" * 100)
