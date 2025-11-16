# ANTM Retail Analytics: Complete Multi-Modal Data System

A comprehensive data architecture combining **DuckDB** (structured SQL analytics), **LanceDB** (vector embeddings for semantic search), and **PDF processing** for a complete retail analytics platform.

## System Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                       ANTM Retail Data System                        │
├─────────────────────────────────────────────────────────────────────┤
│                                                                       │
│  STRUCTURED DATA          LOGS & EVENTS           PDF DOCUMENTS      │
│  ┌─────────────┐         ┌──────────────┐       ┌──────────────┐   │
│  │  Parquet    │         │ JSONL/CSV/   │       │  97K+ PDFs   │   │
│  │   Files     │         │  Text Logs   │       │  (~914K pgs) │   │
│  │  (16 files) │         │ (16M events) │       │              │   │
│  └──────┬──────┘         └──────┬───────┘       └──────┬───────┘   │
│         │                       │                       │            │
│         ▼                       ▼                       ▼            │
│  ┌──────────────┐       ┌──────────────┐       ┌──────────────┐   │
│  │   DuckDB     │       │   DuckDB +   │       │   LanceDB    │   │
│  │  Canonical   │       │   LanceDB    │       │   Document   │   │
│  │   Tables     │       │   Hybrid     │       │   Chunks     │   │
│  │              │       │              │       │              │   │
│  │ • customers  │       │ • Structured │       │ • Text chunks│   │
│  │ • orders     │       │   fields →   │       │ • Embeddings │   │
│  │ • inventory  │       │   DuckDB     │       │ • Metadata   │   │
│  │ • txns       │       │ • Text →     │       │              │   │
│  │              │       │   Embeddings │       │              │   │
│  └──────────────┘       └──────────────┘       └──────────────┘   │
│         │                       │                       │            │
│         └───────────────────────┴───────────────────────┘            │
│                                 │                                    │
│                                 ▼                                    │
│                    ┌───────────────────────┐                        │
│                    │  Unified Query Layer  │                        │
│                    │  • SQL Analytics      │                        │
│                    │  • Vector Search      │                        │
│                    │  • Hybrid Queries     │                        │
│                    └───────────────────────┘                        │
└─────────────────────────────────────────────────────────────────────┘
```

## Data Summary

### Structured Data (DuckDB)
- **Source**: 16 Parquet files
- **Database**: `antm_retail.duckdb` (204MB)
- **Tables**: 22 total
  - 16 base tables (from Parquet)
  - 6 canonical tables (denormalized views)
  - 12 event tables (log structured data)
- **Records**: 3.5M+ transactions, customers, inventory
- **Time Range**: 2018-2023 (6 years)

### Log Events (DuckDB + LanceDB Hybrid)
- **Source**: 16M+ events across JSONL, CSV, text files
- **Processed**: 85,400 events embedded (sample)
- **LanceDB Tables**: 6 event types
  - App events, CS tickets, deletion requests
  - Experiments, page performance, promos
- **DuckDB Event Tables**: 12 structured event types
- **Embeddings**: 384-dimensional vectors

### PDF Documents (LanceDB)
- **Source**: 97,216 PDFs (~914K pages)
- **Processed**: 301 documents (sample)
- **Chunks**: 656 embedded text chunks
- **Document Types**: 10 categories
  - Sales receipts (65K), Purchase orders (2.2K)
  - Shipping manifests (13K), Product catalogs (24)
  - Store reports (36), Annual reports (6)
  - And 4 more types...
- **Chunking**: 200-800 tokens with metadata

## Databases Created

### 1. DuckDB (`antm_retail.duckdb`)

**Canonical Tables:**
| Table | Rows | Description |
|-------|------|-------------|
| customers | 80,906 | Complete customer profiles |
| orders | 887,562 | Multi-channel orders |
| order_line_items | 890,704 | Order details |
| transactions | 1,049,703 | Sales & returns ledger |
| inventory_snapshots | 270,000 | Inventory over time |
| shipments | 214,970 | Fulfillment tracking |

**Event Tables:**
- app_events, cs_tickets, deletion_requests
- experiments, page_performance, promo_usage
- clickstream, emails, web_sessions
- operations, transaction_logs, web_access

### 2. LanceDB (`lancedb/`)

**Log Tables:**
| Table | Chunks | Description |
|-------|--------|-------------|
| logs_app_event | 10,000 | User interactions |
| logs_cs_ticket | 9,200 | Support tickets |
| logs_experiment | 10,000 | A/B tests |
| logs_page_performance | 10,000 | Web analytics |
| logs_promo | 46,000 | Promo usage |
| logs_deletion_request | 200 | GDPR requests |

**Document Tables:**
| Table | Chunks | Covers |
|-------|--------|--------|
| docs_sales_receipts | 100 | Transaction receipts |
| docs_purchase_orders | 100 | PO documents |
| docs_shipping_manifests | 100 | Shipping docs |
| docs_inventory_receiving | 80 | Receiving reports |
| docs_product_catalogs | 73 | Product catalogs |
| docs_warehouse_picking_slips | 53 | Picking slips |
| docs_quarterly_reports | 44 | Quarterly financials |
| docs_promotional_flyers | 41 | Marketing flyers |
| docs_store_reports | 33 | Store performance |
| docs_annual_reports | 32 | Annual financials |

**Total**: 86,056 embedded vectors (85.4K logs + 656 docs)

## Capabilities

### SQL Analytics (DuckDB)
✓ Fast aggregations & joins
✓ Time-series analysis
✓ Multi-table complex queries
✓ Columnar storage (efficient)

### Semantic Search (LanceDB)
✓ Natural language queries
✓ Similarity search
✓ No exact keyword matching needed
✓ Vector indexing (fast)

### Hybrid Queries (Both)
✓ Vector search → SQL joins
✓ Filter by meaning, analyze by structure
✓ Cross-modal analytics
✓ Enriched results

## Use Cases Enabled

### 1. Customer Analytics
```sql
-- DuckDB: Find high-value customers
SELECT c.name, SUM(o.total_sales) as revenue
FROM customers c JOIN orders o ON c.customer_key = o.customer_key
GROUP BY c.name ORDER BY revenue DESC LIMIT 10;
```

```python
# LanceDB: Find similar support tickets
query = "customer wants refund for damaged product"
results = cs_tickets_table.search(query_vector).limit(5)
```

### 2. Operational Intelligence
```sql
-- DuckDB: Inventory warnings by warehouse
SELECT warehouse, item, current_qty
FROM event_operations
WHERE log_level = 'WARN' AND event_type = 'low_stock';
```

```python
# LanceDB: Find similar operational issues
query = "warehouse shipment delayed inventory shortage"
results = operations_table.search(query_vector)
```

### 3. Document Search
```python
# LanceDB: Search across 97K+ PDFs
query = "purchase order for electronics from supplier delivered to warehouse 3"
results = purchase_orders_table.search(query_vector).limit(10)
```

### 4. Marketing Analytics
```sql
-- DuckDB: Promo code performance
SELECT promo_code, COUNT(*) as usage, SUM(discount_amount) as total_discount
FROM event_promo_usage GROUP BY promo_code ORDER BY total_discount DESC;
```

```python
# LanceDB: Find campaigns by description
query = "holiday discount promotion electronics"
results = promo_table.search(query_vector)
```

## Scripts & Tools

### Setup & ETL
| Script | Purpose |
|--------|---------|
| `setup_duckdb.py` | Load Parquet → DuckDB |
| `run_migrations.py` | Create canonical tables |
| `logs_etl.py` | Process logs → DuckDB + LanceDB |
| `pdf_etl.py` | Extract PDFs → LanceDB |

### Querying
| Script | Purpose |
|--------|---------|
| `example_queries.py` | SQL analytics examples |
| `hybrid_search_examples.py` | Hybrid DuckDB + LanceDB queries |
| `pdf_search_examples.py` | PDF semantic search |

### Exploration
| Script | Purpose |
|--------|---------|
| `explore_schemas.py` | Inspect Parquet schemas |
| `explore_logs.py` | Inspect log formats |
| `explore_pdfs.py` | Inspect PDF structure |

## Quick Start

### 1. DuckDB Setup
```bash
python setup_duckdb.py       # Load Parquet files
python run_migrations.py      # Create canonical tables
python example_queries.py     # Run sample queries
```

### 2. Log Processing
```bash
python logs_etl.py                    # Process logs
python hybrid_search_examples.py       # Hybrid queries
```

### 3. PDF Processing
```bash
python pdf_etl.py                # Extract & embed PDFs
python pdf_search_examples.py     # Search documents
```

## Query Examples

### Pure SQL (DuckDB)
```python
import duckdb
conn = duckdb.connect('antm_retail.duckdb')

# Top selling products
result = conn.execute("""
    SELECT i.product_name, SUM(oli.quantity) as units_sold
    FROM order_line_items oli
    JOIN item i ON oli.item_key = i.i_item_sk
    GROUP BY i.product_name
    ORDER BY units_sold DESC
    LIMIT 10
""").df()
```

### Pure Vector (LanceDB)
```python
import lancedb
from sentence_transformers import SentenceTransformer

lance_db = lancedb.connect('lancedb')
model = SentenceTransformer('all-MiniLM-L6-v2')

# Semantic search
query = "damaged product complaint"
query_vector = model.encode(query).tolist()

table = lance_db.open_table("logs_cs_ticket")
results = table.search(query_vector).limit(5).to_list()
```

### Hybrid (Both)
```python
# 1. Semantic search in LanceDB
deletion_table = lance_db.open_table("logs_deletion_request")
results = deletion_table.search(query_vector).limit(10).to_list()

# 2. Extract IDs and join with DuckDB
customer_sks = [json.loads(r['raw_data'])['customer_sk'] for r in results]

# 3. Enrich with SQL
customer_data = conn.execute(f"""
    SELECT * FROM customers
    WHERE customer_key IN ({','.join(map(str, customer_sks))})
""").df()
```

## Performance

| Operation | Latency | Notes |
|-----------|---------|-------|
| DuckDB aggregation | 10-50ms | On 3.5M records |
| DuckDB joins | 100-500ms | Multi-table |
| LanceDB vector search | 100-200ms | On 86K vectors |
| Hybrid query | 200-300ms | Vector + SQL join |
| PDF extraction | 1-5s/page | With chunking |
| Embedding generation | 200ms/batch | 100 texts |

## Scaling

### Current State (Demo)
- Parquet: All 16 files loaded ✓
- Logs: 85K events (sample from 16M)
- PDFs: 301 docs (sample from 97K)

### Scale to Production
```python
# Adjust sample sizes in logs_etl.py
SAMPLE_SIZES = {
    'app_events': 3000000,  # All 3M events
    'clickstream': 3000000,  # All 3M events
    # ... scale to full dataset
}

# Adjust sample sizes in pdf_etl.py
SAMPLE_SIZES = {
    'sales_receipts': 65644,  # All receipts
    'purchase_orders': 2191,   # All POs
    # ... scale to all 97K PDFs
}
```

### Infrastructure for Full Scale
- **Storage**: ~500GB for full embeddings
- **Memory**: 32GB+ RAM recommended
- **Processing**: ~24 hours for full ETL
- **GPU**: Optional, 5-10x faster embeddings

## Technology Stack

### Core Databases
- **DuckDB** 1.4.2 - OLAP SQL database
- **LanceDB** 0.25.3 - Vector database
- **PyArrow** 21.0.0 - Columnar data

### ML & Embeddings
- **sentence-transformers** 5.1.2
- **PyTorch** 2.9.1
- **all-MiniLM-L6-v2** model (384-dim)

### PDF Processing
- **pdfplumber** 0.11.8 - Text extraction
- **pypdfium2** 5.0.0 - PDF parsing

### Python Libraries
- pandas, numpy, scikit-learn
- tqdm (progress bars)
- pydantic (validation)

## File Structure

```
C:\Users\Salen Nhean\Downloads\antm\
├── antm_retail.duckdb          # Main DuckDB database
├── lancedb/                    # LanceDB vector store
│   ├── logs_*/                 # Log event tables
│   └── docs_*/                 # PDF document tables
│
├── sql/                        # SQL schemas
│   ├── 01_customers.sql
│   ├── 02_orders_and_line_items.sql
│   ├── 03_inventory_snapshots.sql
│   ├── 04_shipments.sql
│   ├── 05_transactions.sql
│   ├── 06_event_tables.sql
│   └── 07_documents_extracted.sql
│
├── ETL Scripts
│   ├── setup_duckdb.py         # Parquet → DuckDB
│   ├── run_migrations.py       # Create canonical tables
│   ├── logs_etl.py             # Logs → Hybrid
│   └── pdf_etl.py              # PDFs → LanceDB
│
├── Query Scripts
│   ├── example_queries.py       # SQL examples
│   ├── hybrid_search_examples.py# Hybrid queries
│   └── pdf_search_examples.py   # PDF search
│
├── Exploration Scripts
│   ├── explore_schemas.py
│   ├── explore_logs.py
│   └── explore_pdfs.py
│
└── Documentation
    ├── README.md               # DuckDB guide
    ├── LOGS_README.md          # Logs/Hybrid guide
    └── COMPLETE_SYSTEM_README.md  # This file

antm/                           # Source data
├── data/
│   ├── *.parquet              # 16 Parquet files
│   └── logs/                  # 16M+ log events
│       ├── *.jsonl
│       ├── *.csv
│       └── *.txt
└── */pdf/                     # 97K+ PDF documents
```

## Next Steps

### Immediate Extensions
1. **Process more logs**: Scale from 85K → 16M events
2. **Process more PDFs**: Scale from 301 → 97K documents
3. **Add more canonical tables**: Products, promotions, etc.
4. **Build dashboards**: Grafana, Metabase, or Streamlit

### Advanced Features
1. **Real-time ingestion**: Stream new logs/docs
2. **Fine-tuned embeddings**: Domain-specific models
3. **Hybrid indexes**: Combine vector + BM25
4. **API layer**: REST API for queries
5. **Caching**: Redis for frequently accessed results

### Production Hardening
1. **Incremental updates**: Timestamp-based loading
2. **Error handling**: Retry logic, validation
3. **Monitoring**: Track ETL performance
4. **Backup/Recovery**: Database snapshots
5. **Access control**: Authentication, authorization

## Business Value

### Analytics Capabilities
✓ 360° customer view
✓ Product performance tracking
✓ Inventory optimization
✓ Revenue analysis
✓ A/B testing insights

### Operational Efficiency
✓ Fast document search (no manual browsing)
✓ Semantic log search (find issues by description)
✓ Cross-modal analytics (combine structured + unstructured)
✓ Automated data extraction (vs manual entry)

### Cost Savings
✓ Open-source stack (no licensing fees)
✓ Efficient storage (columnar + vector compression)
✓ Fast queries (no need for large clusters)
✓ Local-first (can run on single machine)

## Support & Documentation

- **DuckDB Docs**: https://duckdb.org/docs/
- **LanceDB Docs**: https://lancedb.github.io/lancedb/
- **Sentence Transformers**: https://www.sbert.net/

## License

Dataset and code for educational/demonstration purposes.

---

**Built with**: DuckDB • LanceDB • PyTorch • pdfplumber
**Data**: 3.5M transactions • 85K log events • 656 PDF chunks
**Scalable to**: 16M log events • 97K PDFs • Billions of records
