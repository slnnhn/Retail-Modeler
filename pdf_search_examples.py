"""
PDF Document Search Examples
Demonstrates semantic search across 97K+ PDF documents using LanceDB
"""

import lancedb
from sentence_transformers import SentenceTransformer

# Configuration
LANCEDB_PATH = r'C:\Users\Salen Nhean\Downloads\antm\lancedb'

# Initialize
print("Connecting to LanceDB...")
lance_db = lancedb.connect(LANCEDB_PATH)
embedding_model = SentenceTransformer('all-MiniLM-L6-v2')

print("\n" + "="*80)
print("PDF Document Search Examples")
print("="*80)

# List available document tables
doc_tables = [t for t in lance_db.table_names() if t.startswith('docs_')]
print(f"\nAvailable document types: {len(doc_tables)}")
for table in doc_tables:
    t = lance_db.open_table(table)
    print(f"  {table:<40} {t.count_rows():>6} chunks")

# Example 1: Search receipts
print("\n\n1. SEMANTIC SEARCH: Find receipts with electronics purchases")
print("-"*80)

query = "purchased television and electronics items"
query_vector = embedding_model.encode(query).tolist()

receipts_table = lance_db.open_table("docs_sales_receipts")
results = receipts_table.search(query_vector).limit(5).to_list()

print(f"Query: '{query}'\n")
for i, result in enumerate(results, 1):
    print(f"\n{i}. Document: {result['doc_id']}")
    print(f"   Page: {result['page']}")
    print(f"   Distance: {result.get('_distance', 0):.4f}")
    print(f"   Text preview:")
    print(f"   {result['text'][:200]}...")

# Example 2: Search purchase orders
print("\n\n2. SEARCH PURCHASE ORDERS: Find orders for specific suppliers")
print("-"*80)

query = "order from supplier for furniture and home goods delivered to warehouse"
query_vector = embedding_model.encode(query).tolist()

po_table = lance_db.open_table("docs_purchase_orders")
results = po_table.search(query_vector).limit(5).to_list()

print(f"Query: '{query}'\n")
for i, result in enumerate(results, 1):
    print(f"\n{i}. Document: {result['doc_id']}")
    print(f"   Page: {result['page']} | Tokens: {result['token_count']}")
    print(f"   Text preview:")
    print(f"   {result['text'][:250]}...")

# Example 3: Search shipping manifests
print("\n\n3. SEARCH MANIFESTS: Find shipments by carrier or tracking")
print("-"*80)

query = "express delivery shipped via priority carrier with tracking number"
query_vector = embedding_model.encode(query).tolist()

manifest_table = lance_db.open_table("docs_shipping_manifests")
results = manifest_table.search(query_vector).limit(5).to_list()

print(f"Query: '{query}'\n")
for i, result in enumerate(results, 1):
    print(f"\n{i}. Document: {result['doc_id']}")
    print(f"   Similarity: {1 - result.get('_distance', 1):.2%}")
    print(f"   Text preview:")
    print(f"   {result['text'][:200]}...")

# Example 4: Search product catalogs
print("\n\n4. SEARCH CATALOGS: Find products by description")
print("-"*80)

query = "clothing and apparel for men and women fall collection"
query_vector = embedding_model.encode(query).tolist()

catalog_table = lance_db.open_table("docs_product_catalogs")
results = catalog_table.search(query_vector).limit(5).to_list()

print(f"Query: '{query}'\n")
for i, result in enumerate(results, 1):
    print(f"\n{i}. Catalog: {result['doc_id']}")
    print(f"   Page: {result['page']}")
    print(f"   Content:")
    print(f"   {result['text'][:300]}...")

# Example 5: Cross-document search
print("\n\n5. CROSS-DOCUMENT SEARCH: Find any document mentioning specific topics")
print("-"*80)

query = "inventory receiving warehouse shipment delivery confirmation"
query_vector = embedding_model.encode(query).tolist()

print(f"Query: '{query}'\n")
print("Searching across all document types...\n")

all_results = []
for table_name in doc_tables:
    table = lance_db.open_table(table_name)
    results = table.search(query_vector).limit(2).to_list()
    for result in results:
        result['source_table'] = table_name
        all_results.append(result)

# Sort by distance
all_results.sort(key=lambda x: x.get('_distance', 999))

for i, result in enumerate(all_results[:10], 1):
    doc_type = result['source_table'].replace('docs_', '')
    print(f"{i}. {doc_type:<25} | Doc: {result['doc_id'][:40]}")
    print(f"   Similarity: {1 - result.get('_distance', 1):.2%}")
    print(f"   Preview: {result['text'][:150]}...")
    print()

# Example 6: Filtering by document type
print("\n\n6. FILTERED SEARCH: Find reports with revenue metrics")
print("-"*80)

query = "total revenue fiscal year store performance transactions"
query_vector = embedding_model.encode(query).tolist()

# Search across report types
report_tables = [t for t in doc_tables if 'report' in t]
print(f"Searching {len(report_tables)} report types: {', '.join(report_tables)}\n")

for table_name in report_tables:
    print(f"\n{table_name}:")
    table = lance_db.open_table(table_name)
    results = table.search(query_vector).limit(3).to_list()

    for i, result in enumerate(results, 1):
        print(f"  {i}. {result['doc_id'][:50]}")
        print(f"     {result['text'][:120]}...")

print("\n" + "="*80)
print("PDF Search Complete!")
print("="*80)

print("\nKey Capabilities:")
print("✓ Semantic search across 656 document chunks (sample)")
print("✓ 10 document types searchable")
print("✓ Scalable to full 97K+ PDFs corpus")
print("✓ Cross-document search")
print("✓ Filtered searches by document type")
print("✓ Natural language queries (no exact keywords needed)")

print("\nDocument Types Available:")
for table in sorted(doc_tables):
    doc_type = table.replace('docs_', '').replace('_', ' ').title()
    count = lance_db.open_table(table).count_rows()
    print(f"  • {doc_type:<35} {count:>5} chunks")

print("\nScale: From 301 sample docs → 97,216 total PDFs available")
