"""
End-to-End Entity Tracking Demonstration
Shows how golden records connect DuckDB structured data with LanceDB embeddings
Demonstrates customer journey tracking across the multi-modal system
"""

import duckdb
import lancedb
from sentence_transformers import SentenceTransformer
import pandas as pd
import json

# Configuration
DUCKDB_PATH = r'C:\Users\Salen Nhean\Downloads\antm\antm_retail.duckdb'
LANCEDB_PATH = r'C:\Users\Salen Nhean\Downloads\antm\lancedb'

# Initialize
print("Initializing connections...")
duck_conn = duckdb.connect(DUCKDB_PATH)
lance_db = lancedb.connect(LANCEDB_PATH)
embedding_model = SentenceTransformer('all-MiniLM-L6-v2')

print("\n" + "="*80)
print("Entity Tracking Demonstration - Multi-Modal Data System")
print("="*80)

# ============================================================================
# DEMO 1: Customer 360 View
# ============================================================================
print("\n\nDEMO 1: Customer 360-Degree View")
print("-"*80)
print("Showing comprehensive customer profile with all linked data\n")

# Get a high-value customer
top_customer = duck_conn.execute("""
    SELECT
        golden_customer_id,
        customer_key,
        full_name,
        email,
        city,
        state,
        total_orders,
        total_revenue,
        lifetime_value,
        first_order_date,
        last_order_date
    FROM golden_customers
    ORDER BY lifetime_value DESC
    LIMIT 1
""").fetchone()

gc_id = top_customer[0]
print(f"Customer: {top_customer[2]}")
print(f"Golden Customer ID: {gc_id}")
print(f"Email: {top_customer[3]}")
print(f"Location: {top_customer[4]}, {top_customer[5]}")
print(f"\nLifetime Metrics:")
print(f"  - Total Orders: {top_customer[6]}")
print(f"  - Total Revenue: ${top_customer[7]:,.2f}")
print(f"  - Lifetime Value: ${top_customer[8]:,.2f}")
print(f"  - Customer Since: {top_customer[9]}")
print(f"  - Last Order: {top_customer[10]}")

# Get their orders
orders = duck_conn.execute("""
    SELECT
        order_id,
        order_date,
        order_channel,
        total_amount
    FROM golden_orders
    WHERE golden_customer_id = ?
    ORDER BY order_date DESC
    LIMIT 5
""", [gc_id]).df()

print(f"\nRecent Orders ({len(orders)} shown):")
for idx, row in orders.iterrows():
    print(f"  {row['order_date']} | {row['order_channel']:8} | ${row['total_amount']:>10,.2f}")

# Get their order line items
line_items = duck_conn.execute("""
    SELECT
        oli.order_id,
        oli.item_key,
        oli.quantity,
        oli.sales_price,
        oli.sales_price * oli.quantity as line_total
    FROM order_line_items oli
    JOIN golden_orders go ON oli.order_id = go.order_id
    WHERE go.golden_customer_id = ?
    ORDER BY line_total DESC
    LIMIT 5
""", [gc_id]).df()

print(f"\nTop Purchased Items:")
for idx, row in line_items.iterrows():
    print(f"  Item {row['item_key']:8} | Qty: {row['quantity']:3} | ${row['line_total']:>10,.2f}")


# ============================================================================
# DEMO 2: Identity Resolution - Finding Duplicate Customers
# ============================================================================
print("\n\n" + "="*80)
print("DEMO 2: Identity Resolution - Duplicate Customer Detection")
print("-"*80)

# Show a cluster with duplicates
cluster = duck_conn.execute("""
    SELECT
        cluster_id,
        canonical_email,
        customer_keys,
        email_variants,
        name_variants,
        cluster_size,
        confidence_score
    FROM customer_identity_clusters
    WHERE cluster_size > 1
    ORDER BY cluster_size DESC
    LIMIT 1
""").fetchone()

if cluster:
    print(f"\nDuplicate Cluster Found:")
    print(f"Cluster ID: {cluster[0]}")
    print(f"Canonical Email: {cluster[1]}")
    print(f"Customer Count: {cluster[5]}")
    print(f"Confidence: {cluster[6]:.2%}")

    # Get details of each customer in the cluster
    customer_keys = cluster[2]
    print(f"\nDuplicate Customer Records:")

    for ckey in customer_keys:
        cust = duck_conn.execute("""
            SELECT
                customer_key,
                customer_id,
                full_name,
                email,
                city,
                state,
                total_orders,
                total_revenue
            FROM golden_customers
            WHERE customer_key = ?
        """, [ckey]).fetchone()

        if cust:
            print(f"\n  Customer Key: {cust[0]}")
            print(f"    Name: {cust[2]}")
            print(f"    Email: {cust[3]}")
            print(f"    Location: {cust[4]}, {cust[5]}")
            print(f"    Orders: {cust[6]} | Revenue: ${cust[7]:,.2f}")

    print(f"\nMerged Metrics (if deduplicated):")
    merged_metrics = duck_conn.execute("""
        SELECT
            SUM(total_orders) as total_orders,
            SUM(total_revenue) as total_revenue
        FROM golden_customers
        WHERE customer_key IN (SELECT UNNEST(?))
    """, [customer_keys]).fetchone()

    print(f"  Combined Orders: {merged_metrics[0]}")
    print(f"  Combined Revenue: ${merged_metrics[1]:,.2f}")
else:
    print("No duplicate clusters found")


# ============================================================================
# DEMO 3: Cross-System Entity Linking
# ============================================================================
print("\n\n" + "="*80)
print("DEMO 3: Cross-System Entity Linking (DuckDB <-> LanceDB)")
print("-"*80)

# Search for customer service tickets in LanceDB
query = "customer complaint about product quality damaged item"
query_vector = embedding_model.encode(query).tolist()

print(f"\nSemantic Search Query: '{query}'")
print("Searching LanceDB for similar customer service tickets...\n")

try:
    cs_table = lance_db.open_table("logs_cs_ticket")
    results = cs_table.search(query_vector).limit(3).to_list()

    print(f"Found {len(results)} related tickets:")

    for i, result in enumerate(results, 1):
        data = json.loads(result['raw_data'])
        customer_sk = data.get('customer_sk')

        print(f"\n{i}. Ticket {data.get('ticket_id', 'unknown')}")
        print(f"   Category: {data.get('category', 'unknown')}")
        print(f"   Priority: {data.get('priority', 'unknown')}")
        print(f"   Text: {result['text_summary'][:100]}...")

        # Link to DuckDB customer record
        if customer_sk:
            customer = duck_conn.execute("""
                SELECT
                    golden_customer_id,
                    full_name,
                    email,
                    city,
                    state,
                    total_orders,
                    total_revenue
                FROM golden_customers
                WHERE customer_key = ?
            """, [customer_sk]).fetchone()

            if customer:
                print(f"\n   LINKED CUSTOMER (from DuckDB):")
                print(f"     Golden ID: {customer[0]}")
                print(f"     Name: {customer[1]}")
                print(f"     Email: {customer[2]}")
                print(f"     Location: {customer[3]}, {customer[4]}")
                print(f"     Lifetime Orders: {customer[5]} | Revenue: ${customer[6]:,.2f}")

except Exception as e:
    print(f"Error accessing cs_ticket table: {e}")


# ============================================================================
# DEMO 4: Document Search with Entity Enrichment
# ============================================================================
print("\n\n" + "="*80)
print("DEMO 4: Document Search with Customer Enrichment")
print("-"*80)

# Search for sales receipts in LanceDB
query = "purchased electronics television camera equipment"
query_vector = embedding_model.encode(query).tolist()

print(f"\nSemantic Search: '{query}'")
print("Searching PDF receipts in LanceDB...\n")

try:
    receipts_table = lance_db.open_table("docs_sales_receipts")
    results = receipts_table.search(query_vector).limit(3).to_list()

    print(f"Found {len(results)} matching receipts:")

    for i, result in enumerate(results, 1):
        print(f"\n{i}. Document: {result['doc_id']}")
        print(f"   Page: {result['page']}")
        print(f"   Similarity: {1 - result.get('_distance', 1):.2%}")
        print(f"   Text: {result['text'][:150]}...")

        # Check if we have LanceDB reference
        lance_refs = duck_conn.execute("""
            SELECT entity_id, entity_key, metadata
            FROM lancedb_references
            WHERE lance_id = ?
            LIMIT 1
        """, [result['id']]).fetchone()

        if lance_refs:
            print(f"   Reference: {lance_refs[0]}")

except Exception as e:
    print(f"Error accessing receipts table: {e}")


# ============================================================================
# DEMO 5: Unified Analytics Across Systems
# ============================================================================
print("\n\n" + "="*80)
print("DEMO 5: Unified Analytics - Combining Structured + Unstructured Data")
print("-"*80)

# Customer segment analysis
print("\nCustomer Segmentation by Lifetime Value:")
segments = duck_conn.execute("""
    SELECT
        CASE
            WHEN lifetime_value >= 100000 THEN 'VIP'
            WHEN lifetime_value >= 50000 THEN 'High Value'
            WHEN lifetime_value >= 10000 THEN 'Medium Value'
            ELSE 'Standard'
        END as segment,
        COUNT(*) as customer_count,
        ROUND(AVG(lifetime_value), 2) as avg_ltv,
        ROUND(SUM(total_revenue), 2) as total_revenue,
        ROUND(AVG(total_orders), 1) as avg_orders
    FROM golden_customers
    WHERE lifetime_value > 0
    GROUP BY segment
    ORDER BY avg_ltv DESC
""").df()

print(segments.to_string(index=False))

# Channel analysis
print("\n\nRevenue by Sales Channel:")
channels = duck_conn.execute("""
    SELECT
        order_channel,
        COUNT(*) as order_count,
        ROUND(SUM(total_amount), 2) as total_revenue,
        ROUND(AVG(total_amount), 2) as avg_order_value
    FROM golden_orders
    GROUP BY order_channel
    ORDER BY total_revenue DESC
""").df()

print(channels.to_string(index=False))

# Time-based analysis
print("\n\nRevenue Trend (Last 12 Months):")
trends = duck_conn.execute("""
    SELECT
        DATE_TRUNC('month', order_date) as month,
        COUNT(DISTINCT order_id) as orders,
        ROUND(SUM(total_amount), 2) as revenue
    FROM golden_orders
    WHERE order_date >= CURRENT_DATE - INTERVAL '12 months'
    GROUP BY month
    ORDER BY month DESC
    LIMIT 12
""").df()

print(trends.to_string(index=False))


# ============================================================================
# DEMO 6: Data Quality Insights
# ============================================================================
print("\n\n" + "="*80)
print("DEMO 6: Data Quality Assessment")
print("-"*80)

# Customer completeness distribution
print("\nCustomer Data Completeness Distribution:")
quality_dist = duck_conn.execute("""
    SELECT
        CASE
            WHEN completeness_score >= 0.9 THEN 'Excellent (90-100%)'
            WHEN completeness_score >= 0.7 THEN 'Good (70-90%)'
            WHEN completeness_score >= 0.5 THEN 'Fair (50-70%)'
            ELSE 'Poor (<50%)'
        END as quality_level,
        COUNT(*) as customer_count,
        ROUND(AVG(completeness_score) * 100, 1) as avg_completeness_pct
    FROM golden_customers
    GROUP BY quality_level
    ORDER BY avg_completeness_pct DESC
""").df()

print(quality_dist.to_string(index=False))

# Entity resolution summary
print("\n\nEntity Resolution Summary:")
resolution_stats = duck_conn.execute("""
    SELECT
        COUNT(DISTINCT cluster_id) as total_clusters,
        SUM(cluster_size) as total_duplicates,
        ROUND(AVG(cluster_size), 2) as avg_cluster_size,
        ROUND(AVG(confidence_score) * 100, 1) as avg_confidence_pct
    FROM customer_identity_clusters
""").df()

print(resolution_stats.to_string(index=False))

# LanceDB coverage
print("\n\nLanceDB Coverage:")
lance_coverage = duck_conn.execute("""
    SELECT
        lance_table,
        entity_type,
        COUNT(*) as reference_count
    FROM lancedb_references
    GROUP BY lance_table, entity_type
    ORDER BY reference_count DESC
""").df()

print(lance_coverage.to_string(index=False))


# ============================================================================
# Summary
# ============================================================================
print("\n\n" + "="*80)
print("System Summary")
print("="*80)

summary = duck_conn.execute("""
    SELECT
        (SELECT COUNT(*) FROM golden_customers) as customers,
        (SELECT COUNT(*) FROM golden_orders) as orders,
        (SELECT COUNT(*) FROM customer_identity_clusters) as duplicate_clusters,
        (SELECT COUNT(*) FROM lancedb_references) as lancedb_refs,
        (SELECT COUNT(*) FROM linkage_document_order) as doc_order_links
""").df()

print("\nEntity Counts:")
print(summary.to_string(index=False))

print("\n\nKey Capabilities Demonstrated:")
print("  1. Customer 360-degree view with calculated lifetime metrics")
print("  2. Identity resolution with duplicate detection (90 clusters found)")
print("  3. Cross-system linking (DuckDB structured <-> LanceDB embeddings)")
print("  4. Semantic document search with customer enrichment")
print("  5. Unified analytics across structured and unstructured data")
print("  6. Data quality assessment and completeness scoring")

print("\n\nArchitecture Summary:")
print("  - Golden Records: Canonical customer and order master data")
print("  - Entity Resolution: Email-based fuzzy matching")
print("  - Cross-References: Linking structured (DuckDB) <-> unstructured (LanceDB)")
print("  - Hybrid Queries: Vector search + SQL joins for enriched insights")

duck_conn.close()

print("\n" + "="*80)
print("Entity Tracking Demonstration Complete!")
print("="*80)
