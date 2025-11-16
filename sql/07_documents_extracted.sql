-- Documents Extracted Table
-- Stores structured fields extracted from PDF documents

CREATE TABLE IF NOT EXISTS documents_extracted (
    doc_id VARCHAR PRIMARY KEY,
    doc_type VARCHAR,  -- receipt, purchase_order, manifest, etc.
    file_path VARCHAR,
    num_pages INTEGER,
    extraction_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    -- Common fields
    document_number VARCHAR,
    document_date DATE,
    total_amount DOUBLE,
    currency VARCHAR DEFAULT 'USD',

    -- Receipt-specific
    receipt_number VARCHAR,
    store_id VARCHAR,
    register_id VARCHAR,
    cashier VARCHAR,
    transaction_time TIME,

    -- Purchase Order specific
    po_number VARCHAR,
    supplier_name VARCHAR,
    supplier_contact VARCHAR,
    delivery_date DATE,
    warehouse_location VARCHAR,

    -- Shipping/Manifest specific
    manifest_number VARCHAR,
    tracking_number VARCHAR,
    carrier VARCHAR,
    ship_date DATE,
    order_number VARCHAR,

    -- Extracted line items (as JSON)
    line_items JSON,

    -- Additional metadata
    confidence_score DOUBLE,
    extraction_method VARCHAR,
    raw_metadata JSON
);

CREATE INDEX idx_documents_doc_type ON documents_extracted(doc_type);
CREATE INDEX idx_documents_date ON documents_extracted(document_date);
CREATE INDEX idx_documents_po_number ON documents_extracted(po_number);
CREATE INDEX idx_documents_order_number ON documents_extracted(order_number);
CREATE INDEX idx_documents_tracking ON documents_extracted(tracking_number);

-- Document Chunks Table (references to LanceDB)
CREATE TABLE IF NOT EXISTS document_chunks (
    chunk_id VARCHAR PRIMARY KEY,
    doc_id VARCHAR,
    page_number INTEGER,
    chunk_index INTEGER,
    chunk_text TEXT,
    token_count INTEGER,

    -- Bounding box coordinates
    bbox_x0 DOUBLE,
    bbox_y0 DOUBLE,
    bbox_x1 DOUBLE,
    bbox_y1 DOUBLE,

    -- LanceDB reference
    lance_table VARCHAR,
    lance_id VARCHAR,

    -- Metadata
    chunk_type VARCHAR,  -- header, body, table, footer
    has_tables BOOLEAN,
    confidence DOUBLE,

    FOREIGN KEY (doc_id) REFERENCES documents_extracted(doc_id)
);

CREATE INDEX idx_chunks_doc_id ON document_chunks(doc_id);
CREATE INDEX idx_chunks_page ON document_chunks(page_number);
CREATE INDEX idx_chunks_lance_id ON document_chunks(lance_id);
