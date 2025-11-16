-- Linkage and Golden Record Tables
-- Connects structured data (DuckDB) with unstructured data (LanceDB)
-- Implements entity resolution and canonical records

-- ============================================================================
-- ENTITY LINKAGE TABLES
-- ============================================================================

-- Document-to-Order Linkage
CREATE TABLE IF NOT EXISTS linkage_document_order (
    linkage_id VARCHAR PRIMARY KEY,
    doc_id VARCHAR,
    doc_type VARCHAR,
    order_id VARCHAR,
    confidence DOUBLE DEFAULT 1.0,
    linkage_method VARCHAR,  -- exact_match, fuzzy_match, extracted
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_linkage_doc_order_doc ON linkage_document_order(doc_id);
CREATE INDEX idx_linkage_doc_order_order ON linkage_document_order(order_id);

-- Document-to-Customer Linkage
CREATE TABLE IF NOT EXISTS linkage_document_customer (
    linkage_id VARCHAR PRIMARY KEY,
    doc_id VARCHAR,
    doc_type VARCHAR,
    customer_key BIGINT,
    customer_id VARCHAR,
    confidence DOUBLE DEFAULT 1.0,
    linkage_method VARCHAR,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_linkage_doc_customer_doc ON linkage_document_customer(doc_id);
CREATE INDEX idx_linkage_doc_customer_cust ON linkage_document_customer(customer_key);

-- Event-to-Transaction Linkage
CREATE TABLE IF NOT EXISTS linkage_event_transaction (
    linkage_id VARCHAR PRIMARY KEY,
    event_id VARCHAR,
    event_type VARCHAR,
    transaction_id VARCHAR,
    order_id VARCHAR,
    customer_key BIGINT,
    confidence DOUBLE DEFAULT 1.0,
    linkage_method VARCHAR,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_linkage_event_txn ON linkage_event_transaction(transaction_id);

-- LanceDB Reference Table (maps LanceDB IDs to DuckDB entities)
CREATE TABLE IF NOT EXISTS lancedb_references (
    lance_id VARCHAR PRIMARY KEY,
    lance_table VARCHAR,
    entity_type VARCHAR,  -- customer, order, product, document
    entity_id VARCHAR,
    entity_key BIGINT,
    metadata JSON,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_lance_ref_table ON lancedb_references(lance_table);
CREATE INDEX idx_lance_ref_entity ON lancedb_references(entity_type, entity_id);

-- ============================================================================
-- GOLDEN RECORD TABLES (Canonical Master Data)
-- ============================================================================

-- Golden Customer Records
CREATE TABLE IF NOT EXISTS golden_customers (
    golden_customer_id VARCHAR PRIMARY KEY,

    -- Primary identifiers
    customer_key BIGINT,  -- From main customers table
    customer_id VARCHAR,

    -- Contact information (best/most recent)
    email VARCHAR,
    phone VARCHAR,

    -- Demographic info (consolidated)
    first_name VARCHAR,
    last_name VARCHAR,
    full_name VARCHAR,
    gender VARCHAR,
    birth_date DATE,

    -- Address (most recent)
    address_line1 VARCHAR,
    city VARCHAR,
    state VARCHAR,
    zip VARCHAR,
    country VARCHAR,

    -- Business metrics (calculated)
    total_orders INTEGER,
    total_revenue DOUBLE,
    lifetime_value DOUBLE,
    first_order_date DATE,
    last_order_date DATE,
    customer_since DATE,

    -- Data quality
    completeness_score DOUBLE,  -- 0-1, how complete is this record
    confidence_score DOUBLE,     -- 0-1, confidence in deduplication
    source_count INTEGER,        -- How many sources contributed

    -- Metadata
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    source_systems JSON  -- List of systems this customer appears in
);

CREATE INDEX idx_golden_customer_key ON golden_customers(customer_key);
CREATE INDEX idx_golden_customer_email ON golden_customers(email);
CREATE INDEX idx_golden_customer_name ON golden_customers(last_name, first_name);

-- Golden Order Records
CREATE TABLE IF NOT EXISTS golden_orders (
    golden_order_id VARCHAR PRIMARY KEY,

    -- Order identifiers
    order_id VARCHAR,
    order_number VARCHAR,  -- Alternative ID from documents

    -- Customer linkage
    golden_customer_id VARCHAR,
    customer_key BIGINT,

    -- Order details
    order_date DATE,
    order_channel VARCHAR,  -- store, web, catalog

    -- Financial
    subtotal DOUBLE,
    tax DOUBLE,
    shipping DOUBLE,
    discounts DOUBLE,
    total_amount DOUBLE,

    -- Fulfillment
    ship_date DATE,
    delivery_date DATE,
    fulfillment_status VARCHAR,

    -- References to other systems
    receipt_doc_id VARCHAR,
    manifest_doc_id VARCHAR,
    invoice_doc_id VARCHAR,

    -- Data quality
    completeness_score DOUBLE,
    source_count INTEGER,

    -- Metadata
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    source_systems JSON
);

CREATE INDEX idx_golden_order_id ON golden_orders(order_id);
CREATE INDEX idx_golden_order_customer ON golden_orders(golden_customer_id);
CREATE INDEX idx_golden_order_date ON golden_orders(order_date);

-- Golden Document Records
CREATE TABLE IF NOT EXISTS golden_documents (
    golden_doc_id VARCHAR PRIMARY KEY,

    -- Document identifiers
    doc_id VARCHAR,
    doc_type VARCHAR,
    doc_number VARCHAR,  -- PO number, invoice number, etc.

    -- Linkages
    golden_customer_id VARCHAR,
    golden_order_id VARCHAR,

    -- Document details
    document_date DATE,
    total_amount DOUBLE,
    currency VARCHAR DEFAULT 'USD',

    -- Specific fields by type
    po_number VARCHAR,
    invoice_number VARCHAR,
    tracking_number VARCHAR,
    shipment_id VARCHAR,

    -- Parties involved
    supplier_name VARCHAR,
    warehouse_location VARCHAR,
    carrier VARCHAR,

    -- PDF reference
    file_path VARCHAR,
    page_count INTEGER,

    -- LanceDB references
    lance_table VARCHAR,
    chunk_count INTEGER,

    -- Data quality
    extraction_confidence DOUBLE,
    completeness_score DOUBLE,

    -- Metadata
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_golden_doc_type ON golden_documents(doc_type);
CREATE INDEX idx_golden_doc_number ON golden_documents(doc_number);
CREATE INDEX idx_golden_doc_customer ON golden_documents(golden_customer_id);
CREATE INDEX idx_golden_doc_order ON golden_documents(golden_order_id);

-- ============================================================================
-- CUSTOMER IDENTITY RESOLUTION
-- ============================================================================

-- Customer Identity Clusters (for fuzzy matching)
CREATE TABLE IF NOT EXISTS customer_identity_clusters (
    cluster_id VARCHAR PRIMARY KEY,
    canonical_email VARCHAR,
    canonical_phone VARCHAR,
    canonical_name VARCHAR,

    -- Members of this cluster
    customer_keys BIGINT[],
    customer_ids VARCHAR[],

    -- Matching signals
    email_variants VARCHAR[],
    phone_variants VARCHAR[],
    name_variants VARCHAR[],
    address_variants VARCHAR[],

    -- Cluster quality
    cluster_size INTEGER,
    confidence_score DOUBLE,
    resolution_method VARCHAR,  -- exact, fuzzy, manual

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_cluster_email ON customer_identity_clusters(canonical_email);
CREATE INDEX idx_cluster_phone ON customer_identity_clusters(canonical_phone);

-- ============================================================================
-- CROSS-REFERENCE VIEWS
-- ============================================================================

-- Unified Customer View
CREATE OR REPLACE VIEW v_unified_customer AS
SELECT
    gc.golden_customer_id,
    gc.customer_key,
    gc.full_name,
    gc.email,
    gc.phone,
    gc.city,
    gc.state,

    -- Order metrics
    gc.total_orders,
    gc.total_revenue,
    gc.lifetime_value,
    gc.first_order_date,
    gc.last_order_date,

    -- Document counts
    COUNT(DISTINCT gd.golden_doc_id) as document_count,

    -- Event counts (from linkage)
    COUNT(DISTINCT ldc.doc_id) as linked_doc_count,

    gc.created_at,
    gc.updated_at
FROM golden_customers gc
LEFT JOIN golden_documents gd ON gc.golden_customer_id = gd.golden_customer_id
LEFT JOIN linkage_document_customer ldc ON gc.customer_key = ldc.customer_key
GROUP BY
    gc.golden_customer_id, gc.customer_key, gc.full_name, gc.email, gc.phone,
    gc.city, gc.state, gc.total_orders, gc.total_revenue, gc.lifetime_value,
    gc.first_order_date, gc.last_order_date, gc.created_at, gc.updated_at;

-- Unified Order View
CREATE OR REPLACE VIEW v_unified_order AS
SELECT
    go.golden_order_id,
    go.order_id,
    go.order_date,
    go.order_channel,
    go.total_amount,

    -- Customer info
    gc.full_name as customer_name,
    gc.email as customer_email,

    -- Document references
    go.receipt_doc_id,
    go.manifest_doc_id,

    -- Fulfillment
    go.ship_date,
    go.delivery_date,
    go.fulfillment_status,

    go.created_at
FROM golden_orders go
LEFT JOIN golden_customers gc ON go.golden_customer_id = gc.golden_customer_id;

-- Document-Order-Customer Cross Reference
CREATE OR REPLACE VIEW v_doc_order_customer_xref AS
SELECT
    gd.golden_doc_id,
    gd.doc_type,
    gd.doc_number,
    gd.document_date,

    go.golden_order_id,
    go.order_id,
    go.order_date,

    gc.golden_customer_id,
    gc.full_name as customer_name,
    gc.email,

    gd.total_amount as doc_amount,
    go.total_amount as order_amount,

    gd.file_path,
    gd.lance_table
FROM golden_documents gd
LEFT JOIN golden_orders go ON gd.golden_order_id = go.golden_order_id
LEFT JOIN golden_customers gc ON gd.golden_customer_id = gc.golden_customer_id;
