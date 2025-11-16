"""
Hybrid Search Examples: DuckDB (SQL) + LanceDB (Vector Search)
Demonstrates combining structured queries with semantic search
"""

import duckdb
import lancedb
from sentence_transformers import SentenceTransformer
import pandas as pd

# Configuration
DUCKDB_PATH = r'C:\Users\Salen Nhean\Downloads\antm\antm_retail.duckdb'
LANCEDB_PATH = r'C:\Users\Salen Nhean\Downloads\antm\lancedb'

# Initialize connections
print("Connecting to databases...")
duck_conn = duckdb.connect(DUCKDB_PATH, read_only=True)
lance_db = lancedb.connect(LANCEDB_PATH)
embedding_model = SentenceTransformer('all-MiniLM-L6-v2')

print("\n" + "="*80)
print("Hybrid Search Examples: DuckDB + LanceDB")
print("="*80)

# Example 1: Semantic Search in LanceDB
print("\n1. SEMANTIC SEARCH: Find customer service tickets about damaged products")
print("-"*80)

query_text = "product arrived damaged and broken"
query_vector = embedding_model.encode(query_text).tolist()

cs_tickets_table = lance_db.open_table("logs_cs_ticket")
results = cs_tickets_table.search(query_vector).limit(5).to_list()

print(f"Query: '{query_text}'\n")
print("Top 5 Similar Tickets:")
for i, result in enumerate(results, 1):
    print(f"\n{i}. Distance: {result.get('_distance', 0):.4f}")
    print(f"   Text: {result['text'][:150]}...")
    print(f"   Timestamp: {result['timestamp']}")

# Example 2: Hybrid - Semantic search + Join with customer data
print("\n\n2. HYBRID SEARCH: Semantic search + Customer demographics")
print("-"*80)

query_text = "request to delete my personal data and account information"
query_vector = embedding_model.encode(query_text).tolist()

deletion_table = lance_db.open_table("logs_deletion_request")
search_results = deletion_table.search(query_vector).limit(10).to_list()

print(f"Query: '{query_text}'\n")
print("Deletion requests matched, with customer details:")

# Extract customer_sks from search results
import json
for result in search_results[:3]:
    raw_data = json.loads(result['raw_data'])
    customer_sk = raw_data.get('customer_sk')

    # Query DuckDB for customer details
    customer_info = duck_conn.execute(f"""
        SELECT
            customer_id,
            first_name || ' ' || last_name AS name,
            email,
            city,
            state
        FROM customers
        WHERE customer_key = {customer_sk}
    """).fetchone()

    print(f"\n  Request ID: {raw_data.get('request_id')}")
    print(f"  Status: {raw_data.get('status')}")
    print(f"  Customer: {customer_info[1] if customer_info else 'Unknown'} ({customer_info[2] if customer_info else 'N/A'})")
    print(f"  Location: {customer_info[3] if customer_info else 'Unknown'}, {customer_info[4] if customer_info else 'N/A'}")
    print(f"  Match text: {result['text'][:120]}...")

# Example 3: Time-based filtering in LanceDB + Aggregation in DuckDB
print("\n\n3. HYBRID ANALYTICS: Semantic search + Time-based SQL analytics")
print("-"*80)

query_text = "discount code promotion applied successfully"
query_vector = embedding_model.encode(query_text).tolist()

promo_table = lance_db.open_table("logs_promo")
promo_results = promo_table.search(query_vector).limit(100).to_list()

print(f"Query: '{query_text}'\n")
print(f"Found {len(promo_results)} semantically similar promo events")

# Extract data and analyze with DuckDB
promo_data = []
for result in promo_results:
    raw_data = json.loads(result['raw_data'])
    promo_data.append({
        'promo_code': raw_data.get('promo_code'),
        'category': raw_data.get('category'),
        'discount_amount': raw_data.get('discount_amount', 0),
        'timestamp': raw_data.get('timestamp')
    })

df_promo = pd.DataFrame(promo_data)
promo_stats = duck_conn.execute("""
    SELECT
        promo_code,
        category,
        COUNT(*) as usage_count,
        AVG(discount_amount) as avg_discount,
        SUM(discount_amount) as total_discount
    FROM df_promo
    GROUP BY promo_code, category
    ORDER BY total_discount DESC
    LIMIT 5
""").df()

print("\nTop promo codes from matched events:")
print(promo_stats.to_string(index=False))

# Example 4: Multi-table join with vector search
print("\n\n4. COMPLEX HYBRID: App events (vector) + Orders (SQL) + Customers (SQL)")
print("-"*80)

query_text = "user added expensive electronics item to shopping cart"
query_vector = embedding_model.encode(query_text).tolist()

app_events_table = lance_db.open_table("logs_app_event")
app_results = app_events_table.search(query_vector).limit(20).to_list()

print(f"Query: '{query_text}'\n")

# Analyze customer purchase patterns
customer_sks = set()
item_sks = set()

for result in app_results:
    raw_data = json.loads(result['raw_data'])
    customer_sks.add(raw_data.get('customer_sk'))
    item_sks.add(raw_data.get('item_sk'))

if customer_sks and item_sks:
    customer_sks_str = ','.join(map(str, list(customer_sks)[:10]))
    item_sks_str = ','.join(map(str, list(item_sks)[:10]))

    purchase_analysis = duck_conn.execute(f"""
        SELECT
            i.i_category as category,
            i.i_brand as brand,
            COUNT(DISTINCT oli.order_id) as order_count,
            SUM(oli.extended_sales_price) as total_sales,
            AVG(oli.sales_price) as avg_price
        FROM order_line_items oli
        JOIN item i ON oli.item_key = i.i_item_sk
        WHERE oli.customer_key IN ({customer_sks_str})
          AND oli.item_key IN ({item_sks_str})
        GROUP BY i.i_category, i.i_brand
        ORDER BY total_sales DESC
        LIMIT 5
    """).df()

    print("Actual purchases by these customers for similar items:")
    print(purchase_analysis.to_string(index=False))

# Example 5: Combining experiment data (vector) with revenue analysis (SQL)
print("\n\n5. A/B TEST ANALYSIS: Experiment events (vector) + Revenue metrics (SQL)")
print("-"*80)

query_text = "user clicked checkout button after viewing discount"
query_vector = embedding_model.encode(query_text).tolist()

experiment_table = lance_db.open_table("logs_experiment")
exp_results = experiment_table.search(query_vector).limit(50).to_list()

print(f"Query: '{query_text}'\n")

# Analyze experiment performance
exp_data = []
for result in exp_results:
    raw_data = json.loads(result['raw_data'])
    exp_data.append({
        'experiment_id': raw_data.get('experiment_id'),
        'variant': raw_data.get('variant'),
        'revenue': raw_data.get('revenue', 0),
        'event_type': raw_data.get('event_type')
    })

df_exp = pd.DataFrame(exp_data)
exp_stats = duck_conn.execute("""
    SELECT
        experiment_id,
        variant,
        event_type,
        COUNT(*) as event_count,
        SUM(revenue) as total_revenue,
        AVG(revenue) as avg_revenue
    FROM df_exp
    WHERE revenue > 0
    GROUP BY experiment_id, variant, event_type
    ORDER BY total_revenue DESC
""").df()

print("Experiment performance for similar events:")
print(exp_stats.to_string(index=False))

print("\n" + "="*80)
print("Hybrid Search Complete!")
print("="*80)
print("\nKey Capabilities Demonstrated:")
print("1. Semantic search in LanceDB (find similar events by meaning)")
print("2. Hybrid queries (vector search + SQL joins)")
print("3. Time-based filtering + aggregation")
print("4. Multi-table analytics combining vector and relational data")
print("5. A/B test analysis with semantic event matching")

duck_conn.close()
