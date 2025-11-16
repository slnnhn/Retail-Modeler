"""
Log ETL Pipeline: DuckDB + LanceDB Hybrid
Extracts structured fields to DuckDB and embeds text content in LanceDB
"""

import json
import csv
import re
import os
from datetime import datetime
from typing import Dict, List, Any
import duckdb
import lancedb
from sentence_transformers import SentenceTransformer
from tqdm import tqdm

# Configuration
LOGS_DIR = r'C:\Users\Salen Nhean\Downloads\antm\antm\data\logs'
DUCKDB_PATH = r'C:\Users\Salen Nhean\Downloads\antm\antm_retail.duckdb'
LANCEDB_PATH = r'C:\Users\Salen Nhean\Downloads\antm\lancedb'

# Initialize connections
print("Initializing databases and embedding model...")
duck_conn = duckdb.connect(DUCKDB_PATH)
lance_db = lancedb.connect(LANCEDB_PATH)

# Load embedding model (using a smaller, faster model)
print("Loading embedding model (this may take a moment)...")
embedding_model = SentenceTransformer('all-MiniLM-L6-v2')  # 384-dim embeddings
print(f"Model loaded: {embedding_model.get_sentence_embedding_dimension()} dimensions")

# Create event tables in DuckDB
print("\nCreating DuckDB event tables...")
with open(r'C:\Users\Salen Nhean\Downloads\antm\sql\06_event_tables.sql', 'r') as f:
    event_tables_sql = f.read()
    duck_conn.execute(event_tables_sql)
print("Event tables created!")


def create_text_summary(data: Dict[str, Any], event_type: str) -> str:
    """Create a natural language summary of the event for embedding"""
    if event_type == 'app_event':
        return f"App event: {data.get('event', 'unknown')} by customer {data.get('customer_sk', 'unknown')} for item {data.get('item_sk', 'unknown')} with quantity {data.get('quantity', 0)}"

    elif event_type == 'cs_ticket':
        return f"Customer service ticket {data.get('ticket_id', 'unknown')}: {data.get('category', 'unknown')} issue with priority {data.get('priority', 'unknown')} for customer {data.get('customer_sk', 'unknown')}"

    elif event_type == 'deletion_request':
        notes = data.get('notes', '')
        return f"Data deletion request {data.get('request_id', 'unknown')} from {data.get('requester_email', 'unknown')}: {notes} Status: {data.get('status', 'unknown')}"

    elif event_type == 'experiment':
        return f"Experiment {data.get('experiment_id', 'unknown')} variant {data.get('variant', 'unknown')}: {data.get('event_type', 'unknown')} event with revenue ${data.get('revenue', 0)}"

    elif event_type == 'page_performance':
        return f"Page {data.get('page_url', 'unknown')} in category {data.get('category', 'unknown')} loaded in {data.get('load_time_seconds', 0):.2f} seconds. Conversion: {data.get('converted', False)}"

    elif event_type == 'promo':
        return f"Promo code {data.get('promo_code', 'unknown')} used for {data.get('category', 'unknown')} item with ${data.get('discount_amount', 0):.2f} discount on ${data.get('original_price', 0):.2f}"

    elif event_type == 'clickstream':
        return f"Clickstream: {data.get('event_type', 'unknown')} on {data.get('page_url', 'unknown')} from {data.get('referrer', 'direct')} Search: {data.get('search_query', 'none')}"

    elif event_type == 'email':
        return f"Email {data.get('event_type', 'unknown')}: {data.get('email_id', 'unknown')} for campaign {data.get('campaign_id', 'unknown')} to customer {data.get('customer_sk', 'unknown')}"

    elif event_type == 'web_session':
        return f"Web session event: {data.get('event_type', 'unknown')} from IP {data.get('ip_address', 'unknown')} for customer {data.get('customer_sk', 'unknown')}"

    elif event_type == 'operation':
        return f"{data.get('log_level', 'INFO')} - {data.get('service', 'unknown')}: {data.get('event_type', 'unknown')} for item {data.get('item_sk', 'unknown')} at warehouse {data.get('warehouse_sk', 'unknown')}"

    elif event_type == 'transaction_log':
        return f"Transaction {data.get('event_type', 'unknown')}: Order {data.get('order_id', 'unknown')} for ${data.get('amount', 0):.2f} - Status: {data.get('status', 'unknown')} Error: {data.get('error_code', 'none')}"

    elif event_type == 'web_access':
        return f"{data.get('http_method', 'GET')} {data.get('url_path', '/')} returned {data.get('http_status', 200)} ({data.get('response_size', 0)} bytes) from {data.get('ip_address', 'unknown')}"

    else:
        return json.dumps(data)


def process_jsonl_file(filename: str, event_type: str, table_name: str, max_records: int = None):
    """Process a JSONL file and load into DuckDB + LanceDB"""
    filepath = os.path.join(LOGS_DIR, filename)

    if not os.path.exists(filepath):
        print(f"  Skipping {filename} - file not found")
        return

    print(f"\nProcessing {filename}...")

    # Read all records
    records = []
    embedding_docs = []

    with open(filepath, 'r') as f:
        for i, line in enumerate(f):
            if max_records and i >= max_records:
                break
            try:
                data = json.loads(line)
                data['event_id'] = i
                data['embedding_id'] = f"{event_type}_{i}"
                records.append(data)

                # Create text summary for embedding
                text_summary = create_text_summary(data, event_type)
                embedding_docs.append({
                    'id': data['embedding_id'],
                    'text': text_summary,
                    'event_type': event_type,
                    'timestamp': data.get('timestamp', ''),
                    'raw_data': json.dumps(data)
                })
            except Exception as e:
                print(f"    Error on line {i}: {e}")
                continue

    if not records:
        print(f"  No records to process")
        return

    print(f"  Loaded {len(records):,} records")

    # Generate embeddings in batches
    batch_size = 100
    print(f"  Generating embeddings...")
    texts = [doc['text'] for doc in embedding_docs]
    embeddings = []

    for i in tqdm(range(0, len(texts), batch_size), desc="  Embedding"):
        batch_texts = texts[i:i+batch_size]
        batch_embeddings = embedding_model.encode(batch_texts, show_progress_bar=False)
        embeddings.extend(batch_embeddings.tolist())

    # Add embeddings to documents
    for doc, emb in zip(embedding_docs, embeddings):
        doc['vector'] = emb

    # Store in LanceDB
    print(f"  Storing in LanceDB...")
    table_lance_name = f"logs_{event_type}"
    try:
        lance_table = lance_db.create_table(table_lance_name, data=embedding_docs, mode="overwrite")
        print(f"  LanceDB table '{table_lance_name}' created with {len(embedding_docs):,} records")
    except Exception as e:
        print(f"  Error creating LanceDB table: {e}")

    # Store structured data in DuckDB
    print(f"  Storing structured data in DuckDB...")
    try:
        duck_conn.execute(f"DELETE FROM {table_name}")  # Clear existing data
        duck_conn.execute(f"INSERT INTO {table_name} SELECT * FROM records")
        count = duck_conn.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0]
        print(f"  DuckDB table '{table_name}' loaded with {count:,} records")
    except Exception as e:
        print(f"  Error loading to DuckDB: {e}")


# Process JSONL files (limit to 10K records each for demo)
print("\n" + "="*80)
print("Processing JSONL Log Files")
print("="*80)

process_jsonl_file('app_events.jsonl', 'app_event', 'event_app_events', max_records=10000)
process_jsonl_file('cs_tickets.jsonl', 'cs_ticket', 'event_cs_tickets', max_records=None)
process_jsonl_file('deletion_requests.jsonl', 'deletion_request', 'event_deletion_requests', max_records=None)
process_jsonl_file('experiment_events.jsonl', 'experiment', 'event_experiments', max_records=10000)
process_jsonl_file('page_performance.jsonl', 'page_performance', 'event_page_performance', max_records=10000)
process_jsonl_file('promo_code_usage.jsonl', 'promo', 'event_promo_usage', max_records=None)

print("\n" + "="*80)
print("ETL Pipeline Complete!")
print("="*80)

# Show summary
print("\nDuckDB Event Tables:")
tables = duck_conn.execute("SHOW TABLES").fetchall()
for table in tables:
    if table[0].startswith('event_'):
        count = duck_conn.execute(f"SELECT COUNT(*) FROM {table[0]}").fetchone()[0]
        print(f"  {table[0]:<35} {count:>10,} rows")

print("\nLanceDB Tables:")
lance_tables = lance_db.table_names()
for table_name in lance_tables:
    if table_name.startswith('logs_'):
        table = lance_db.open_table(table_name)
        count = table.count_rows()
        print(f"  {table_name:<35} {count:>10,} rows")

duck_conn.close()
print("\nDatabases closed. Ready for querying!")
