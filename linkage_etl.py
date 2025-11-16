"""
Linkage ETL Pipeline
Connects DuckDB structured data with LanceDB documents
Implements entity resolution and golden record creation
"""

import duckdb
import lancedb
import pandas as pd
import uuid
from datetime import datetime
from typing import Dict, List, Tuple
from collections import defaultdict
import re
from difflib import SequenceMatcher

# Configuration
DUCKDB_PATH = r'C:\Users\Salen Nhean\Downloads\antm\antm_retail.duckdb'
LANCEDB_PATH = r'C:\Users\Salen Nhean\Downloads\antm\lancedb'

# Initialize connections
print("Connecting to databases...")
duck_conn = duckdb.connect(DUCKDB_PATH)
lance_db = lancedb.connect(LANCEDB_PATH)

print("\n" + "="*80)
print("Linkage ETL Pipeline - Entity Resolution & Golden Records")
print("="*80)


def similarity_ratio(s1: str, s2: str) -> float:
    """Calculate similarity between two strings"""
    if not s1 or not s2:
        return 0.0
    return SequenceMatcher(None, s1.lower(), s2.lower()).ratio()


def normalize_email(email: str) -> str:
    """Normalize email for comparison"""
    if not email:
        return ""
    return email.lower().strip()


def normalize_phone(phone: str) -> str:
    """Normalize phone number for comparison"""
    if not phone:
        return ""
    # Remove all non-digit characters
    return re.sub(r'\D', '', phone)


def extract_order_id_from_text(text: str) -> List[str]:
    """Extract order IDs from document text"""
    order_ids = []

    # Look for various order ID patterns
    patterns = [
        r'Order Number:\s*(\d+)',
        r'Order:\s*(\d+)',
        r'Order #:\s*(\d+)',
        r'STORE-(\d+)',
        r'WEB-(\d+)',
        r'CATALOG-(\d+)'
    ]

    for pattern in patterns:
        matches = re.findall(pattern, text)
        order_ids.extend(matches)

    return order_ids


# ============================================================================
# STEP 1: Populate Golden Customers
# ============================================================================
print("\n\nSTEP 1: Creating Golden Customer Records")
print("-"*80)

# Calculate customer metrics
print("Calculating customer metrics...")
golden_customers_df = duck_conn.execute("""
    WITH customer_metrics AS (
        SELECT
            o.customer_key,
            COUNT(DISTINCT o.order_id) as total_orders,
            SUM(o.total_sales) as total_revenue,
            SUM(o.total_profit) as lifetime_value,
            MIN(o.order_date) as first_order_date,
            MAX(o.order_date) as last_order_date
        FROM orders o
        WHERE o.customer_key IS NOT NULL
        GROUP BY o.customer_key
    )
    SELECT
        'GC-' || CAST(c.customer_key AS VARCHAR) as golden_customer_id,
        c.customer_key,
        c.customer_id,
        c.email,
        NULL::VARCHAR as phone,  -- No phone in source data
        c.first_name,
        c.last_name,
        COALESCE(c.first_name || ' ' || c.last_name, '') as full_name,
        c.gender,
        -- Construct birth_date from year, month, day
        CASE
            WHEN c.birth_year IS NOT NULL AND c.birth_month IS NOT NULL AND c.birth_day IS NOT NULL
            THEN CAST(c.birth_year || '-' || LPAD(CAST(c.birth_month AS VARCHAR), 2, '0') || '-' || LPAD(CAST(c.birth_day AS VARCHAR), 2, '0') AS DATE)
            ELSE NULL
        END as birth_date,
        -- Construct address from components
        TRIM(COALESCE(c.street_number || ' ', '') || COALESCE(c.street_name || ' ', '') || COALESCE(c.street_type, '')) as address_line1,
        c.city,
        c.state,
        c.zip,
        c.country,

        -- Metrics
        COALESCE(cm.total_orders, 0) as total_orders,
        COALESCE(cm.total_revenue, 0.0) as total_revenue,
        COALESCE(cm.lifetime_value, 0.0) as lifetime_value,
        cm.first_order_date,
        cm.last_order_date,
        TRY_CAST(c.last_review_date AS DATE) as customer_since,

        -- Data quality scores (no phone, so adjusted weights)
        (
            (CASE WHEN c.email IS NOT NULL THEN 0.25 ELSE 0.0 END) +
            (CASE WHEN c.first_name IS NOT NULL THEN 0.2 ELSE 0.0 END) +
            (CASE WHEN c.last_name IS NOT NULL THEN 0.2 ELSE 0.0 END) +
            (CASE WHEN c.city IS NOT NULL THEN 0.175 ELSE 0.0 END) +
            (CASE WHEN c.state IS NOT NULL THEN 0.175 ELSE 0.0 END)
        ) as completeness_score,
        1.0 as confidence_score,  -- Exact match, high confidence
        1 as source_count,

        CURRENT_TIMESTAMP as created_at,
        CURRENT_TIMESTAMP as updated_at,
        '["customers_table"]' as source_systems
    FROM customers c
    LEFT JOIN customer_metrics cm ON c.customer_key = cm.customer_key
""").df()

print(f"Inserting {len(golden_customers_df):,} golden customer records...")
duck_conn.execute("DELETE FROM golden_customers")
duck_conn.execute("INSERT INTO golden_customers SELECT * FROM golden_customers_df")

print(f"OK - {len(golden_customers_df):,} golden customers created")

# Show sample
print("\nSample golden customers:")
sample = duck_conn.execute("""
    SELECT golden_customer_id, full_name, city, state, total_orders, total_revenue, completeness_score
    FROM golden_customers
    ORDER BY total_revenue DESC
    LIMIT 5
""").df()
print(sample.to_string(index=False))


# ============================================================================
# STEP 2: Customer Identity Resolution (Fuzzy Matching)
# ============================================================================
print("\n\nSTEP 2: Customer Identity Resolution - Finding Duplicates")
print("-"*80)

# Get customers with email for clustering (no phone in dataset)
customers_for_clustering = duck_conn.execute("""
    SELECT
        customer_key,
        customer_id,
        email,
        full_name,
        COALESCE(first_name, '') || ' ' || COALESCE(last_name, '') as name_normalized
    FROM golden_customers
    WHERE email IS NOT NULL
    ORDER BY customer_key
""").df()

print(f"Analyzing {len(customers_for_clustering):,} customers for potential duplicates...")

# Group by normalized email
email_groups = defaultdict(list)

for idx, row in customers_for_clustering.iterrows():
    if pd.notna(row['email']):
        norm_email = normalize_email(row['email'])
        email_groups[norm_email].append(row['customer_key'])

# Create identity clusters
clusters = []
processed_customers = set()

cluster_count = 0
for email, customer_keys in email_groups.items():
    if len(customer_keys) > 1:  # Potential duplicate
        if not any(ck in processed_customers for ck in customer_keys):
            cluster_id = f"CLUSTER-{uuid.uuid4().hex[:8]}"

            # Get all customer data for this cluster
            cluster_customers = customers_for_clustering[
                customers_for_clustering['customer_key'].isin(customer_keys)
            ]

            # Extract variants
            email_variants = cluster_customers['email'].dropna().unique().tolist()
            name_variants = cluster_customers['full_name'].dropna().unique().tolist()

            clusters.append({
                'cluster_id': cluster_id,
                'canonical_email': email,
                'canonical_phone': None,  # No phone data
                'canonical_name': name_variants[0] if name_variants else None,
                'customer_keys': customer_keys,
                'customer_ids': cluster_customers['customer_id'].tolist(),
                'email_variants': email_variants,
                'phone_variants': [],  # No phone data
                'name_variants': name_variants,
                'address_variants': [],
                'cluster_size': len(customer_keys),
                'confidence_score': 0.95,  # High confidence for email match
                'resolution_method': 'exact_email',
                'created_at': datetime.now(),
                'updated_at': datetime.now()
            })

            processed_customers.update(customer_keys)
            cluster_count += 1

print(f"Found {cluster_count} potential duplicate clusters based on email matching")

# Insert clusters
if clusters:
    clusters_df = pd.DataFrame(clusters)
    duck_conn.execute("DELETE FROM customer_identity_clusters")
    duck_conn.execute("INSERT INTO customer_identity_clusters SELECT * FROM clusters_df")

    print(f"OK - {len(clusters)} identity clusters created")

    # Show sample clusters
    print("\nSample duplicate clusters:")
    sample_clusters = duck_conn.execute("""
        SELECT
            cluster_id,
            canonical_email,
            cluster_size,
            confidence_score,
            resolution_method
        FROM customer_identity_clusters
        ORDER BY cluster_size DESC
        LIMIT 5
    """).df()
    print(sample_clusters.to_string(index=False))
else:
    print("No duplicate clusters found")


# ============================================================================
# STEP 3: Populate Golden Orders
# ============================================================================
print("\n\nSTEP 3: Creating Golden Order Records")
print("-"*80)

golden_orders_df = duck_conn.execute("""
    SELECT DISTINCT
        'GO-' || o.order_id as golden_order_id,
        FIRST(o.order_id) as order_id,
        FIRST(o.order_id) as order_number,

        -- Customer linkage
        'GC-' || CAST(FIRST(o.customer_key) AS VARCHAR) as golden_customer_id,
        FIRST(o.customer_key) as customer_key,

        -- Order details
        FIRST(o.order_date) as order_date,
        FIRST(o.sales_channel) as order_channel,

        -- Financial
        SUM(o.total_sales) as subtotal,
        SUM(o.total_tax) as tax,
        0.0 as shipping,
        0.0 as discounts,
        SUM(o.total_sales) as total_amount,

        -- Fulfillment (we don't have ship/delivery dates in orders table)
        NULL::DATE as ship_date,
        NULL::DATE as delivery_date,
        'completed' as fulfillment_status,

        -- Document references (will be populated by linkage)
        NULL::VARCHAR as receipt_doc_id,
        NULL::VARCHAR as manifest_doc_id,
        NULL::VARCHAR as invoice_doc_id,

        -- Data quality
        0.85 as completeness_score,
        1 as source_count,

        CURRENT_TIMESTAMP as created_at,
        CURRENT_TIMESTAMP as updated_at,
        '["orders_table"]' as source_systems
    FROM orders o
    WHERE o.order_id IS NOT NULL
    GROUP BY o.order_id
""").df()

print(f"Inserting {len(golden_orders_df):,} golden order records...")
duck_conn.execute("DELETE FROM golden_orders")
duck_conn.execute("INSERT INTO golden_orders SELECT * FROM golden_orders_df")

print(f"OK - {len(golden_orders_df):,} golden orders created")

# Show sample
print("\nSample golden orders:")
sample = duck_conn.execute("""
    SELECT golden_order_id, order_date, order_channel, total_amount, golden_customer_id
    FROM golden_orders
    ORDER BY total_amount DESC
    LIMIT 5
""").df()
print(sample.to_string(index=False))


# ============================================================================
# STEP 4: Populate Golden Documents
# ============================================================================
print("\n\nSTEP 4: Creating Golden Document Records")
print("-"*80)

# Check if we have any documents extracted
doc_count = duck_conn.execute("SELECT COUNT(*) as cnt FROM documents_extracted").fetchone()

if doc_count and doc_count[0] > 0:
    golden_documents_df = duck_conn.execute("""
        SELECT
            'GD-' || doc_id as golden_doc_id,
            doc_id,
            doc_type,
            document_number as doc_number,

            -- Linkages (will be populated by linkage step)
            NULL::VARCHAR as golden_customer_id,
            NULL::VARCHAR as golden_order_id,

            -- Document details
            document_date,
            total_amount,
            currency,

            -- Specific fields
            po_number,
            receipt_number as invoice_number,
            tracking_number,
            manifest_number as shipment_id,

            -- Parties
            supplier_name,
            warehouse_location,
            carrier,

            -- PDF reference
            file_path,
            num_pages as page_count,

            -- LanceDB references
            'docs_' || doc_type as lance_table,
            0 as chunk_count,  -- Will be calculated

            -- Data quality
            confidence_score as extraction_confidence,
            0.7 as completeness_score,

            CURRENT_TIMESTAMP as created_at,
            CURRENT_TIMESTAMP as updated_at
        FROM documents_extracted
    """).df()

    print(f"Inserting {len(golden_documents_df):,} golden document records...")
    duck_conn.execute("DELETE FROM golden_documents")
    duck_conn.execute("INSERT INTO golden_documents SELECT * FROM golden_documents_df")

    print(f"OK - {len(golden_documents_df):,} golden documents created")

    # Show sample
    print("\nSample golden documents:")
    sample = duck_conn.execute("""
        SELECT golden_doc_id, doc_type, doc_number, document_date, total_amount
        FROM golden_documents
        LIMIT 5
    """).df()
    print(sample.to_string(index=False))
else:
    print("No documents found in documents_extracted table")
    print("Note: PDF extraction may not have populated structured data due to insertion errors")


# ============================================================================
# STEP 5: Create Document-Order Linkages
# ============================================================================
print("\n\nSTEP 5: Creating Document-Order Linkages")
print("-"*80)

# Link documents to orders by order_number
linkages = []

# Get documents with order numbers
docs_with_orders = duck_conn.execute("""
    SELECT doc_id, doc_type, order_number
    FROM documents_extracted
    WHERE order_number IS NOT NULL
""").df()

if len(docs_with_orders) > 0:
    print(f"Processing {len(docs_with_orders):,} documents with order numbers...")

    for idx, doc_row in docs_with_orders.iterrows():
        order_number = doc_row['order_number']

        # Try to find matching order
        # Order IDs are formatted as STORE-123, WEB-456, CATALOG-789
        # Document order_number might just be the number
        matching_orders = duck_conn.execute("""
            SELECT order_id
            FROM orders
            WHERE order_id LIKE '%' || ? || '%'
            LIMIT 1
        """, [order_number]).fetchall()

        if matching_orders:
            linkages.append({
                'linkage_id': f"LDO-{uuid.uuid4().hex[:12]}",
                'doc_id': doc_row['doc_id'],
                'doc_type': doc_row['doc_type'],
                'order_id': matching_orders[0][0],
                'confidence': 0.9,
                'linkage_method': 'order_number_match',
                'created_at': datetime.now()
            })

    if linkages:
        linkages_df = pd.DataFrame(linkages)
        duck_conn.execute("DELETE FROM linkage_document_order")
        duck_conn.execute("INSERT INTO linkage_document_order SELECT * FROM linkages_df")
        print(f"OK - {len(linkages)} document-order linkages created")
    else:
        print("No matching orders found for documents")
else:
    print("No documents with order numbers found")


# ============================================================================
# STEP 6: Create LanceDB References
# ============================================================================
print("\n\nSTEP 6: Creating LanceDB Reference Mappings")
print("-"*80)

lance_refs = []

# Get all LanceDB tables
lance_tables = lance_db.table_names()
print(f"Found {len(lance_tables)} LanceDB tables")

# Map document chunks
doc_tables = [t for t in lance_tables if t.startswith('docs_')]
print(f"Processing {len(doc_tables)} document tables...")

for table_name in doc_tables:
    try:
        table = lance_db.open_table(table_name)

        # Sample first 100 records
        records = table.to_pandas().head(100)

        for idx, row in records.iterrows():
            lance_refs.append({
                'lance_id': row['id'],
                'lance_table': table_name,
                'entity_type': 'document',
                'entity_id': row['doc_id'],
                'entity_key': None,
                'metadata': {
                    'doc_type': row['doc_type'],
                    'page': row['page'],
                    'token_count': row['token_count']
                },
                'created_at': datetime.now()
            })
    except Exception as e:
        print(f"  Error processing {table_name}: {e}")

if lance_refs:
    # Convert metadata dict to JSON string
    for ref in lance_refs:
        import json
        ref['metadata'] = json.dumps(ref['metadata'])

    lance_refs_df = pd.DataFrame(lance_refs)
    duck_conn.execute("DELETE FROM lancedb_references")
    duck_conn.execute("INSERT INTO lancedb_references SELECT * FROM lance_refs_df")
    print(f"OK - {len(lance_refs)} LanceDB references created")
else:
    print("No LanceDB references created")


# ============================================================================
# Summary and Statistics
# ============================================================================
print("\n\n" + "="*80)
print("Linkage ETL Complete!")
print("="*80)

print("\n\nGolden Record Statistics:")
print("-"*80)

stats = duck_conn.execute("""
    SELECT
        (SELECT COUNT(*) FROM golden_customers) as golden_customers,
        (SELECT COUNT(*) FROM golden_orders) as golden_orders,
        (SELECT COUNT(*) FROM golden_documents) as golden_documents,
        (SELECT COUNT(*) FROM customer_identity_clusters) as identity_clusters,
        (SELECT COUNT(*) FROM linkage_document_order) as doc_order_linkages,
        (SELECT COUNT(*) FROM lancedb_references) as lancedb_references
""").df()

print(stats.to_string(index=False))

print("\n\nTop 10 Customers by Lifetime Value:")
print("-"*80)
top_customers = duck_conn.execute("""
    SELECT
        golden_customer_id,
        full_name,
        city,
        state,
        total_orders,
        ROUND(total_revenue, 2) as total_revenue,
        ROUND(lifetime_value, 2) as lifetime_value,
        ROUND(completeness_score, 2) as completeness
    FROM golden_customers
    ORDER BY lifetime_value DESC
    LIMIT 10
""").df()
print(top_customers.to_string(index=False))

print("\n\nData Quality Metrics:")
print("-"*80)
quality = duck_conn.execute("""
    SELECT
        ROUND(AVG(completeness_score), 3) as avg_completeness,
        ROUND(MIN(completeness_score), 3) as min_completeness,
        ROUND(MAX(completeness_score), 3) as max_completeness,
        COUNT(CASE WHEN completeness_score >= 0.8 THEN 1 END) as high_quality_count,
        COUNT(CASE WHEN completeness_score < 0.5 THEN 1 END) as low_quality_count
    FROM golden_customers
""").df()
print(quality.to_string(index=False))

print("\n\nUnified Customer View Sample:")
print("-"*80)
unified = duck_conn.execute("""
    SELECT
        golden_customer_id,
        full_name,
        email,
        total_orders,
        ROUND(total_revenue, 2) as revenue,
        document_count,
        linked_doc_count
    FROM v_unified_customer
    ORDER BY total_revenue DESC
    LIMIT 5
""").df()
print(unified.to_string(index=False))

duck_conn.close()

print("\n" + "="*80)
print("Entity resolution and golden record creation complete!")
print("="*80)
