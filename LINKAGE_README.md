# Linkage & Golden Records System

Complete entity resolution and master data management layer connecting DuckDB structured data with LanceDB vector embeddings.

## Overview

The linkage system implements:
- **Golden Records**: Canonical master data for customers, orders, and documents
- **Entity Resolution**: Duplicate detection using email-based fuzzy matching
- **Cross-System Linking**: Connections between DuckDB tables and LanceDB embeddings
- **Unified Views**: 360-degree customer views with calculated metrics

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                   Linkage & Golden Records                  │
├─────────────────────────────────────────────────────────────┤
│                                                               │
│  SOURCE DATA           LINKAGE LAYER         GOLDEN RECORDS  │
│  ┌──────────┐         ┌──────────┐          ┌────────────┐ │
│  │ DuckDB   │    ┌────│ Linkage  │────┐     │  Golden    │ │
│  │ Tables   │────│    │  Tables  │    │────▶│  Customers │ │
│  │          │    │    │          │    │     │            │ │
│  │• customers    │    │• doc-order   │     │ • LTV       │ │
│  │• orders  │    │    │• doc-customer│     │ • Metrics   │ │
│  │• docs    │    │    │• event-txn   │     │ • Complete  │ │
│  └──────────┘    │    └──────────┘    │     └────────────┘ │
│                  │                      │                    │
│  ┌──────────┐   │    ┌──────────┐    │     ┌────────────┐ │
│  │ LanceDB  │───┘    │ Identity │    └────▶│  Golden    │ │
│  │ Vectors  │        │ Clusters │          │  Orders    │ │
│  │          │        │          │          │            │ │
│  │• cs_ticket       │ • Email   │          │ • Enriched │ │
│  │• receipts│        │   matching│          │ • Linked   │ │
│  │• logs    │        └──────────┘          └────────────┘ │
│  └──────────┘                                               │
│                                                               │
└─────────────────────────────────────────────────────────────┘
```

## Golden Record Tables

### 1. Golden Customers (`golden_customers`)

Canonical customer master data with calculated lifetime metrics.

**Key Features:**
- Denormalized customer profiles
- Calculated lifetime value (LTV)
- Total orders and revenue
- Completeness and confidence scores
- First/last order dates

**Sample Record:**
```sql
golden_customer_id: GC-8010
full_name: Molly Jackson
email: mjackson9@email.com
city: Franklin, OH
total_orders: 9
total_revenue: $256,035.31
lifetime_value: $156,074.95
completeness_score: 1.0
```

**Record Count:** 80,906 customers

### 2. Golden Orders (`golden_orders`)

Deduplicated order records linking to customers.

**Key Features:**
- Unified order model (store/web/catalog)
- Customer linkage via `golden_customer_id`
- Financial summaries (subtotal, tax, total)
- Document references (receipt, manifest, invoice)
- Fulfillment status

**Sample Record:**
```sql
golden_order_id: GO-CATALOG-34531
order_date: 2019-02-19
order_channel: catalog
total_amount: $337,402.32
golden_customer_id: GC-42180
```

**Record Count:** 613,773 orders (deduplicated from 887K)

### 3. Golden Documents (`golden_documents`)

PDF document master records with structured field extraction.

**Key Features:**
- Document metadata (type, date, amount)
- Linkages to customers and orders
- LanceDB chunk references
- Extraction confidence scores

**Note:** Currently empty due to PDF ETL insertion errors. Schema is ready for population.

## Identity Resolution

### Customer Identity Clusters

Detects potential duplicate customers using email matching.

**Method:**
1. Normalize email addresses (lowercase, trim)
2. Group customers by canonical email
3. Create clusters for emails with multiple customer records
4. Calculate confidence scores

**Results:**
- **90 duplicate clusters found**
- **180 total duplicate records**
- **95% average confidence**
- **Resolution method:** exact_email

**Example Cluster:**
```
Cluster ID: CLUSTER-21e02c52
Canonical Email: jrobinson517@test.com
Customer Count: 2

Customer 1:
  - Name: Julia Robinson
  - Location: Riverton, MI
  - Orders: 14 | Revenue: $11,854.85

Customer 2:
  - Name: John Robinson
  - Location: Oak Ridge, OK
  - Orders: 6 | Revenue: $16,663.32

Merged Metrics:
  - Combined Orders: 20
  - Combined Revenue: $28,518.17
```

## Linkage Tables

### 1. Document-Order Linkage (`linkage_document_order`)

Links PDF documents to orders using extracted identifiers.

**Matching Keys:**
- Order number
- PO number
- Invoice number

**Current Status:** 0 linkages (awaiting document population)

### 2. Document-Customer Linkage (`linkage_document_customer`)

Links documents to customers.

**Matching Keys:**
- Customer ID
- Email address
- Phone number (when available)

### 3. LanceDB References (`lancedb_references`)

Maps LanceDB chunk IDs to DuckDB entities.

**Coverage:** 656 references across 10 document types

**Distribution:**
| Document Type | References |
|---------------|-----------|
| Sales Receipts | 100 |
| Shipping Manifests | 100 |
| Purchase Orders | 100 |
| Inventory Receiving | 80 |
| Product Catalogs | 73 |
| Warehouse Picking Slips | 53 |
| Quarterly Reports | 44 |
| Promotional Flyers | 41 |
| Store Reports | 33 |
| Annual Reports | 32 |

## Unified Views

### v_unified_customer

360-degree customer view combining:
- Golden customer data
- Order metrics
- Document counts
- Linked event counts

**Example Query:**
```sql
SELECT
    golden_customer_id,
    full_name,
    email,
    total_orders,
    total_revenue,
    document_count,
    linked_doc_count
FROM v_unified_customer
ORDER BY total_revenue DESC
LIMIT 10;
```

### v_unified_order

Enriched order view with customer information.

### v_doc_order_customer_xref

Complete cross-reference joining documents, orders, and customers.

## Analytics Capabilities

### 1. Customer Segmentation

Segment customers by lifetime value:

```sql
SELECT
    CASE
        WHEN lifetime_value >= 100000 THEN 'VIP'
        WHEN lifetime_value >= 50000 THEN 'High Value'
        WHEN lifetime_value >= 10000 THEN 'Medium Value'
        ELSE 'Standard'
    END as segment,
    COUNT(*) as customer_count,
    AVG(lifetime_value) as avg_ltv,
    SUM(total_revenue) as total_revenue
FROM golden_customers
GROUP BY segment;
```

**Results:**
| Segment | Customers | Avg LTV | Total Revenue |
|---------|-----------|---------|---------------|
| VIP | 70 | $117,370 | $14.4M |
| High Value | 2,102 | $64,474 | $242.9M |
| Medium Value | 11,097 | $22,300 | $560.6M |
| Standard | 63,692 | $2,932 | $515.9M |

### 2. Channel Analysis

Revenue by sales channel:

| Channel | Orders | Total Revenue | Avg Order Value |
|---------|--------|---------------|-----------------|
| Store | 550,382 | $865.6M | $1,573 |
| Catalog | 45,804 | $782.6M | $17,086 |
| Web | 17,587 | $262.6M | $14,934 |

### 3. Data Quality Assessment

Customer data completeness distribution:

| Quality Level | Customer Count | Avg Completeness |
|---------------|----------------|------------------|
| Excellent (90-100%) | 76,782 | 100.0% |
| Fair (50-70%) | 4,124 | 65.0% |

**Overall Metrics:**
- Average completeness: 98.2%
- High quality records (≥80%): 76,782
- Low quality records (<50%): 0

## ETL Pipeline

### Running the Linkage ETL

```bash
python linkage_etl.py
```

**Process:**
1. Creates golden customer records (80,906)
2. Calculates lifetime metrics (orders, revenue, LTV)
3. Identifies duplicate clusters (90 found)
4. Creates golden order records (613,773)
5. Populates LanceDB references (656)
6. Generates data quality scores

**Duration:** ~30 seconds

**Output:**
- Golden records populated
- Identity clusters created
- Linkage tables ready
- Quality metrics calculated

## Demonstration Scripts

### entity_tracking_demo.py

Comprehensive demonstration of:
1. Customer 360-degree view
2. Identity resolution with duplicates
3. Cross-system entity linking
4. Document search with enrichment
5. Unified analytics
6. Data quality assessment

**Run:**
```bash
python entity_tracking_demo.py
```

## Use Cases

### 1. Customer Lifetime Value Analysis

Find high-value customers and their complete purchase history:

```python
# Get top customer
customer = duck_conn.execute("""
    SELECT * FROM golden_customers
    ORDER BY lifetime_value DESC
    LIMIT 1
""").fetchone()

# Get all their orders
orders = duck_conn.execute("""
    SELECT * FROM golden_orders
    WHERE golden_customer_id = ?
    ORDER BY order_date DESC
""", [customer[0]]).fetchall()
```

### 2. Duplicate Customer Deduplication

Identify and merge duplicate customer records:

```python
# Find duplicates
clusters = duck_conn.execute("""
    SELECT * FROM customer_identity_clusters
    WHERE cluster_size > 1
""").fetchall()

# Get customer details for each cluster
for cluster in clusters:
    customer_keys = cluster['customer_keys']
    # Merge records, combine metrics, update references
```

### 3. Cross-Modal Entity Tracking

Search LanceDB for customer service tickets, enrich with DuckDB customer data:

```python
# 1. Semantic search in LanceDB
query = "customer complaint about damaged product"
query_vector = model.encode(query).tolist()
results = cs_table.search(query_vector).limit(10).to_list()

# 2. Extract customer keys
customer_keys = [json.loads(r['raw_data'])['customer_sk'] for r in results]

# 3. Enrich with SQL
customers = duck_conn.execute("""
    SELECT * FROM golden_customers
    WHERE customer_key IN (SELECT UNNEST(?))
""", [customer_keys]).fetchall()
```

### 4. Document-to-Customer Linking

Search PDF receipts, link to customer purchase history:

```python
# Search receipts
query = "electronics purchase television"
results = receipts_table.search(query_vector).limit(5).to_list()

# Link to customers via order_id
for result in results:
    # Extract order_id from document
    # Link to golden_orders
    # Retrieve golden_customer_id
    # Show complete customer profile
```

## Data Quality Metrics

### Completeness Scores

Each golden customer has a completeness score (0-1) based on:
- Email present: 0.25
- First name: 0.20
- Last name: 0.20
- City: 0.175
- State: 0.175

**Total: 1.0 for complete records**

### Confidence Scores

Identity resolution clusters have confidence scores:
- Exact email match: 0.95
- Fuzzy email match: 0.75
- Phone + name match: 0.85
- Manual verification: 1.00

### Source Count

Tracks how many source systems contributed to each golden record.

## Scaling Considerations

### Current State
- **Customers:** 80,906 golden records
- **Orders:** 613,773 deduplicated
- **Duplicate Clusters:** 90 found
- **LanceDB References:** 656 mappings

### Performance
- Linkage ETL runtime: ~30 seconds
- Customer deduplication: <5 seconds
- Cross-system queries: 100-300ms

### Future Enhancements
1. **Add phone number matching** (when data available)
2. **Implement address fuzzy matching**
3. **Create product golden records**
4. **Build real-time linkage updates**
5. **Add machine learning for fuzzy matching**

## File Structure

```
C:\Users\Salen Nhean\Downloads\antm\
├── antm_retail.duckdb          # Main DuckDB database
├── lancedb/                    # LanceDB vector store
│
├── sql/
│   └── 08_linkage_and_golden_records.sql  # Linkage schema
│
├── linkage_etl.py              # ETL pipeline
├── entity_tracking_demo.py      # Demonstration script
│
└── LINKAGE_README.md           # This file
```

## SQL Schema Reference

### Golden Customers Table

```sql
CREATE TABLE golden_customers (
    golden_customer_id VARCHAR PRIMARY KEY,
    customer_key BIGINT,
    customer_id VARCHAR,
    email VARCHAR,
    phone VARCHAR,
    first_name VARCHAR,
    last_name VARCHAR,
    full_name VARCHAR,
    gender VARCHAR,
    birth_date DATE,
    address_line1 VARCHAR,
    city VARCHAR,
    state VARCHAR,
    zip VARCHAR,
    country VARCHAR,
    total_orders INTEGER,
    total_revenue DOUBLE,
    lifetime_value DOUBLE,
    first_order_date DATE,
    last_order_date DATE,
    customer_since DATE,
    completeness_score DOUBLE,
    confidence_score DOUBLE,
    source_count INTEGER,
    created_at TIMESTAMP,
    updated_at TIMESTAMP,
    source_systems JSON
);
```

### Customer Identity Clusters Table

```sql
CREATE TABLE customer_identity_clusters (
    cluster_id VARCHAR PRIMARY KEY,
    canonical_email VARCHAR,
    canonical_phone VARCHAR,
    canonical_name VARCHAR,
    customer_keys BIGINT[],
    customer_ids VARCHAR[],
    email_variants VARCHAR[],
    phone_variants VARCHAR[],
    name_variants VARCHAR[],
    address_variants VARCHAR[],
    cluster_size INTEGER,
    confidence_score DOUBLE,
    resolution_method VARCHAR,
    created_at TIMESTAMP,
    updated_at TIMESTAMP
);
```

## Integration with Existing System

### DuckDB Integration

Golden records build on existing canonical tables:
- `customers` → `golden_customers` (with metrics)
- `orders` → `golden_orders` (deduplicated)
- `documents_extracted` → `golden_documents`

### LanceDB Integration

LanceDB reference table maps vector embeddings to entities:
- Document chunks → `lancedb_references`
- Event logs → entity linkages
- Cross-modal search enabled

### Hybrid Query Pattern

```python
# 1. Vector search (LanceDB)
results = lance_table.search(query_vector).limit(10).to_list()

# 2. Extract entity IDs
entity_ids = [r['entity_id'] for r in results]

# 3. SQL enrichment (DuckDB)
enriched = duck_conn.execute("""
    SELECT gc.*, go.total_amount
    FROM golden_customers gc
    JOIN golden_orders go ON gc.golden_customer_id = go.golden_customer_id
    WHERE gc.golden_customer_id IN (SELECT UNNEST(?))
""", [entity_ids]).fetchall()
```

## Business Value

### Master Data Management
- Single source of truth for customers and orders
- Automated duplicate detection
- Data quality scoring and monitoring

### Analytics Enhancement
- Pre-calculated lifetime metrics
- Fast customer segmentation
- Cross-channel analysis

### Operational Efficiency
- Quick customer lookup by any identifier
- Complete purchase history in single query
- Document linkage for order verification

### Cost Savings
- Reduced duplicate marketing spend
- Better customer targeting with LTV insights
- Automated data quality maintenance

---

**System Status:** Operational
**Golden Records:** 694,679 total (80,906 customers + 613,773 orders)
**Identity Clusters:** 90 duplicates found
**Data Quality:** 98.2% average completeness
**Cross-References:** 656 LanceDB linkages

**Next Steps:**
1. Populate golden_documents from PDF ETL
2. Implement phone number fuzzy matching
3. Add address-based deduplication
4. Create automated refresh schedules
5. Build customer merge workflow
