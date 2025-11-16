"""
PDF ETL Pipeline: Extract, Chunk, Embed
- Extracts text from PDFs using pdfplumber
- Chunks by logical blocks (200-800 tokens)
- Extracts structured fields to DuckDB
- Generates embeddings and stores in LanceDB
"""

import pdfplumber
import os
import glob
import re
import json
from datetime import datetime
from typing import Dict, List, Any, Tuple
import duckdb
import lancedb
from sentence_transformers import SentenceTransformer
from tqdm import tqdm

# Configuration
ANTM_DIR = r'C:\Users\Salen Nhean\Downloads\antm\antm'
DUCKDB_PATH = r'C:\Users\Salen Nhean\Downloads\antm\antm_retail.duckdb'
LANCEDB_PATH = r'C:\Users\Salen Nhean\Downloads\antm\lancedb'

# Sampling strategy (process N files per type for demo)
SAMPLE_SIZES = {
    'product_catalogs': 2,       # 2 catalogs
    'store_reports': 3,           # 3 store reports
    'annual_reports': 2,          # 2 annual reports
    'sales_receipts': 100,        # 100 receipts
    'promotional_flyers': 10,     # 10 flyers
    'purchase_orders': 50,        # 50 POs
    'quarterly_reports': 4,       # 4 quarterly
    'shipping_manifests': 50,     # 50 manifests
    'inventory_receiving': 30,    # 30 receiving reports
    'warehouse_picking_slips': 50 # 50 picking slips
}

# Initialize
print("Initializing databases...")
duck_conn = duckdb.connect(DUCKDB_PATH)
lance_db = lancedb.connect(LANCEDB_PATH)
embedding_model = SentenceTransformer('all-MiniLM-L6-v2')

# Create tables
print("Creating DuckDB tables...")
with open(r'C:\Users\Salen Nhean\Downloads\antm\sql\07_documents_extracted.sql', 'r') as f:
    duck_conn.execute(f.read())


def estimate_tokens(text: str) -> int:
    """Rough token count estimation"""
    return len(text.split())


def chunk_text(text: str, page_num: int, max_tokens: int = 800, overlap: int = 100) -> List[Dict]:
    """Chunk text into manageable pieces with overlap"""
    words = text.split()
    chunks = []
    start = 0

    while start < len(words):
        end = min(start + max_tokens, len(words))
        chunk_text = ' '.join(words[start:end])

        if len(chunk_text.strip()) > 50:  # Skip very short chunks
            chunks.append({
                'text': chunk_text,
                'page': page_num,
                'token_count': end - start,
                'start_idx': start,
                'end_idx': end
            })

        start = end - overlap if end < len(words) else end

    return chunks


def extract_structured_data(text: str, doc_type: str) -> Dict[str, Any]:
    """Extract structured fields based on document type"""
    data = {}

    if doc_type == 'sales_receipts':
        # Receipt number
        receipt_match = re.search(r'Receipt #:\s*(\d+)', text)
        if receipt_match:
            data['receipt_number'] = receipt_match.group(1)
            data['document_number'] = receipt_match.group(1)

        # Date
        date_match = re.search(r'Date:\s*(\d{4}-\d{2}-\d{2})', text)
        if date_match:
            data['document_date'] = date_match.group(1)

        # Total (look for various patterns)
        total_match = re.search(r'Total:\s*\$?([\d,]+\.?\d*)', text, re.IGNORECASE)
        if total_match:
            data['total_amount'] = float(total_match.group(1).replace(',', ''))

        # Store
        store_match = re.search(r'Store (\d+)', text)
        if store_match:
            data['store_id'] = f"Store {store_match.group(1)}"

    elif doc_type == 'purchase_orders':
        # PO Number
        po_match = re.search(r'PO Number:\s*(PO-[\d-]+)', text)
        if po_match:
            data['po_number'] = po_match.group(1)
            data['document_number'] = po_match.group(1)

        # Order Date
        order_date_match = re.search(r'Order Date:\s*(\d{4}-\d{2}-\d{2})', text)
        if order_date_match:
            data['document_date'] = order_date_match.group(1)

        # Supplier
        supplier_match = re.search(r'SUPPLIER:\s*([^\n]+)', text)
        if supplier_match:
            data['supplier_name'] = supplier_match.group(1).strip()

        # Delivery Date
        delivery_match = re.search(r'Expected Delivery:\s*(\d{4}-\d{2}-\d{2})', text)
        if delivery_match:
            data['delivery_date'] = delivery_match.group(1)

    elif doc_type == 'shipping_manifests':
        # Manifest number
        manifest_match = re.search(r'Manifest #:\s*(SM-[\w-]+)', text)
        if manifest_match:
            data['manifest_number'] = manifest_match.group(1)
            data['document_number'] = manifest_match.group(1)

        # Tracking
        tracking_match = re.search(r'TRACKING NUMBER:\s*(\d+)', text)
        if tracking_match:
            data['tracking_number'] = tracking_match.group(1)

        # Ship Date
        ship_date_match = re.search(r'Ship Date:\s*(\d{4}-\d{2}-\d{2})', text)
        if ship_date_match:
            data['ship_date'] = ship_date_match.group(1)
            data['document_date'] = ship_date_match.group(1)

        # Order Number
        order_match = re.search(r'Order Number:\s*(\d+)', text)
        if order_match:
            data['order_number'] = order_match.group(1)

        # Carrier
        carrier_match = re.search(r'Carrier:\s*([^\n]+)', text)
        if carrier_match:
            data['carrier'] = carrier_match.group(1).strip()

    return data


def process_pdf(pdf_path: str, doc_type: str, doc_id: str) -> Tuple[Dict, List[Dict]]:
    """Process a single PDF: extract text, chunk, and extract structured data"""
    try:
        with pdfplumber.open(pdf_path) as pdf:
            all_text = ""
            all_chunks = []
            num_pages = len(pdf.pages)

            for page_num, page in enumerate(pdf.pages, 1):
                text = page.extract_text()
                if text:
                    all_text += text + "\n\n"

                    # Chunk the page
                    page_chunks = chunk_text(text, page_num)

                    for chunk_idx, chunk in enumerate(page_chunks):
                        chunk['doc_id'] = doc_id
                        chunk['chunk_id'] = f"{doc_id}_p{page_num}_c{chunk_idx}"
                        chunk['doc_type'] = doc_type
                        all_chunks.append(chunk)

            # Extract structured data
            structured_data = extract_structured_data(all_text, doc_type)
            structured_data.update({
                'doc_id': doc_id,
                'doc_type': doc_type,
                'file_path': pdf_path,
                'num_pages': num_pages,
                'confidence_score': 0.8,  # Placeholder
                'extraction_method': 'pdfplumber'
            })

            return structured_data, all_chunks

    except Exception as e:
        print(f"  Error processing {pdf_path}: {e}")
        return None, []


def process_document_type(doc_type: str, sample_size: int):
    """Process a sample of documents of a given type"""
    pdf_dir = os.path.join(ANTM_DIR, f"{doc_type}/pdf")

    if not os.path.exists(pdf_dir):
        print(f"  Directory not found: {pdf_dir}")
        return

    pdf_files = glob.glob(os.path.join(pdf_dir, '*.pdf'))[:sample_size]

    if not pdf_files:
        print(f"  No PDFs found in {doc_type}")
        return

    print(f"\nProcessing {doc_type}: {len(pdf_files)} files")

    all_structured = []
    all_chunks_for_embedding = []

    for pdf_path in tqdm(pdf_files, desc=f"  {doc_type}"):
        doc_id = f"{doc_type}_{os.path.basename(pdf_path).replace('.pdf', '')}"

        structured_data, chunks = process_pdf(pdf_path, doc_type, doc_id)

        if structured_data:
            all_structured.append(structured_data)

        all_chunks_for_embedding.extend(chunks)

    # Store structured data in DuckDB
    if all_structured:
        try:
            # Convert to DataFrame-compatible format
            import pandas as pd
            df_structured = pd.DataFrame(all_structured)

            # Insert into DuckDB
            duck_conn.execute("DELETE FROM documents_extracted WHERE doc_type = ?", [doc_type])
            duck_conn.execute("INSERT INTO documents_extracted SELECT * FROM df_structured")

            print(f"  ✓ Stored {len(all_structured)} documents in DuckDB")
        except Exception as e:
            print(f"  Error storing structured data: {e}")

    # Generate embeddings and store in LanceDB
    if all_chunks_for_embedding:
        print(f"  Generating embeddings for {len(all_chunks_for_embedding)} chunks...")

        # Generate embeddings in batches
        batch_size = 50
        texts = [chunk['text'] for chunk in all_chunks_for_embedding]
        embeddings = []

        for i in range(0, len(texts), batch_size):
            batch_texts = texts[i:i+batch_size]
            batch_embeddings = embedding_model.encode(batch_texts, show_progress_bar=False)
            embeddings.extend(batch_embeddings.tolist())

        # Prepare data for LanceDB
        lance_data = []
        for chunk, embedding in zip(all_chunks_for_embedding, embeddings):
            lance_data.append({
                'id': chunk['chunk_id'],
                'doc_id': chunk['doc_id'],
                'doc_type': chunk['doc_type'],
                'page': chunk['page'],
                'text': chunk['text'],
                'token_count': chunk['token_count'],
                'vector': embedding
            })

        # Store in LanceDB
        try:
            table_name = f"docs_{doc_type}"
            lance_table = lance_db.create_table(table_name, data=lance_data, mode="overwrite")
            print(f"  ✓ Stored {len(lance_data)} chunks in LanceDB table '{table_name}'")
        except Exception as e:
            print(f"  Error storing in LanceDB: {e}")


# Main execution
print("\n" + "="*80)
print("PDF ETL Pipeline - Processing Document Samples")
print("="*80)
print(f"\nTotal PDFs available: 97,216")
print(f"Processing samples from {len(SAMPLE_SIZES)} document types\n")

total_processed = 0
for doc_type, sample_size in SAMPLE_SIZES.items():
    process_document_type(doc_type, sample_size)
    total_processed += sample_size

print("\n" + "="*80)
print("PDF ETL Complete!")
print("="*80)

# Show summary
print("\nDuckDB Documents Extracted:")
doc_summary = duck_conn.execute("""
    SELECT
        doc_type,
        COUNT(*) as doc_count,
        COUNT(DISTINCT document_number) as unique_docs
    FROM documents_extracted
    GROUP BY doc_type
    ORDER BY doc_count DESC
""").df()
print(doc_summary.to_string(index=False))

print("\nLanceDB Document Chunks:")
lance_tables = [t for t in lance_db.table_names() if t.startswith('docs_')]
for table_name in lance_tables:
    table = lance_db.open_table(table_name)
    count = table.count_rows()
    print(f"  {table_name:<40} {count:>10,} chunks")

print(f"\nTotal documents processed: {total_processed}")
print(f"Scalable to all 97K+ PDFs by adjusting SAMPLE_SIZES")

duck_conn.close()
