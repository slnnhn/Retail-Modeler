-- Event Tables for Log Data
-- Stores structured fields from logs for fast SQL queries and joins

-- App Events (add_to_cart, view_product, etc.)
CREATE TABLE IF NOT EXISTS event_app_events (
    event_id INTEGER PRIMARY KEY,
    timestamp TIMESTAMP,
    event VARCHAR,
    session_id VARCHAR,
    customer_sk BIGINT,
    item_sk BIGINT,
    quantity INTEGER,
    embedding_id VARCHAR  -- Reference to LanceDB for full event text
);
CREATE INDEX idx_app_events_timestamp ON event_app_events(timestamp);
CREATE INDEX idx_app_events_customer ON event_app_events(customer_sk);
CREATE INDEX idx_app_events_session ON event_app_events(session_id);

-- Customer Service Tickets
CREATE TABLE IF NOT EXISTS event_cs_tickets (
    event_id INTEGER PRIMARY KEY,
    ticket_id VARCHAR,
    timestamp TIMESTAMP,
    category VARCHAR,
    customer_sk BIGINT,
    priority VARCHAR,
    item_sk BIGINT,
    warehouse_sk BIGINT,
    embedding_id VARCHAR
);
CREATE INDEX idx_cs_tickets_timestamp ON event_cs_tickets(timestamp);
CREATE INDEX idx_cs_tickets_customer ON event_cs_tickets(customer_sk);
CREATE INDEX idx_cs_tickets_category ON event_cs_tickets(category);

-- Deletion Requests (GDPR/Privacy)
CREATE TABLE IF NOT EXISTS event_deletion_requests (
    event_id INTEGER PRIMARY KEY,
    request_id VARCHAR,
    timestamp TIMESTAMP,
    customer_sk BIGINT,
    request_source VARCHAR,
    status VARCHAR,
    assigned_to VARCHAR,
    requester_email VARCHAR,
    embedding_id VARCHAR
);
CREATE INDEX idx_deletion_requests_timestamp ON event_deletion_requests(timestamp);
CREATE INDEX idx_deletion_requests_customer ON event_deletion_requests(customer_sk);
CREATE INDEX idx_deletion_requests_status ON event_deletion_requests(status);

-- Experiment Events (A/B Testing)
CREATE TABLE IF NOT EXISTS event_experiments (
    event_id INTEGER PRIMARY KEY,
    timestamp TIMESTAMP,
    experiment_id VARCHAR,
    variant VARCHAR,
    session_id VARCHAR,
    event_type VARCHAR,
    revenue DOUBLE,
    embedding_id VARCHAR
);
CREATE INDEX idx_experiments_timestamp ON event_experiments(timestamp);
CREATE INDEX idx_experiments_experiment_id ON event_experiments(experiment_id);
CREATE INDEX idx_experiments_variant ON event_experiments(variant);

-- Page Performance
CREATE TABLE IF NOT EXISTS event_page_performance (
    event_id INTEGER PRIMARY KEY,
    timestamp TIMESTAMP,
    page_url VARCHAR,
    category VARCHAR,
    load_time_seconds DOUBLE,
    session_id VARCHAR,
    converted BOOLEAN,
    embedding_id VARCHAR
);
CREATE INDEX idx_page_performance_timestamp ON event_page_performance(timestamp);
CREATE INDEX idx_page_performance_category ON event_page_performance(category);
CREATE INDEX idx_page_performance_session ON event_page_performance(session_id);

-- Promo Code Usage
CREATE TABLE IF NOT EXISTS event_promo_usage (
    event_id INTEGER PRIMARY KEY,
    timestamp TIMESTAMP,
    event VARCHAR,
    promo_code VARCHAR,
    customer_sk BIGINT,
    order_id VARCHAR,
    item_sk BIGINT,
    category VARCHAR,
    original_price DOUBLE,
    discount_amount DOUBLE,
    embedding_id VARCHAR
);
CREATE INDEX idx_promo_usage_timestamp ON event_promo_usage(timestamp);
CREATE INDEX idx_promo_usage_customer ON event_promo_usage(customer_sk);
CREATE INDEX idx_promo_usage_promo_code ON event_promo_usage(promo_code);

-- Clickstream Events
CREATE TABLE IF NOT EXISTS event_clickstream (
    event_id INTEGER PRIMARY KEY,
    timestamp TIMESTAMP,
    session_id VARCHAR,
    customer_sk BIGINT,
    event_type VARCHAR,
    page_url VARCHAR,
    search_query VARCHAR,
    item_sk BIGINT,
    referrer VARCHAR,
    embedding_id VARCHAR
);
CREATE INDEX idx_clickstream_timestamp ON event_clickstream(timestamp);
CREATE INDEX idx_clickstream_customer ON event_clickstream(customer_sk);
CREATE INDEX idx_clickstream_session ON event_clickstream(session_id);

-- Email Events
CREATE TABLE IF NOT EXISTS event_emails (
    event_id VARCHAR PRIMARY KEY,
    event_type VARCHAR,
    email_id VARCHAR,
    customer_sk BIGINT,
    timestamp TIMESTAMP,
    campaign_id VARCHAR,
    embedding_id VARCHAR
);
CREATE INDEX idx_emails_timestamp ON event_emails(timestamp);
CREATE INDEX idx_emails_customer ON event_emails(customer_sk);
CREATE INDEX idx_emails_campaign ON event_emails(campaign_id);

-- Web Sessions
CREATE TABLE IF NOT EXISTS event_web_sessions (
    event_id INTEGER PRIMARY KEY,
    timestamp TIMESTAMP,
    event_type VARCHAR,
    customer_sk BIGINT,
    ip_address VARCHAR,
    session_id VARCHAR,
    embedding_id VARCHAR
);
CREATE INDEX idx_web_sessions_timestamp ON event_web_sessions(timestamp);
CREATE INDEX idx_web_sessions_customer ON event_web_sessions(customer_sk);
CREATE INDEX idx_web_sessions_session ON event_web_sessions(session_id);

-- Operations Log Events
CREATE TABLE IF NOT EXISTS event_operations (
    event_id INTEGER PRIMARY KEY,
    timestamp TIMESTAMP,
    log_level VARCHAR,
    service VARCHAR,
    event_type VARCHAR,
    item_sk BIGINT,
    warehouse_sk BIGINT,
    current_qty INTEGER,
    threshold INTEGER,
    embedding_id VARCHAR
);
CREATE INDEX idx_operations_timestamp ON event_operations(timestamp);
CREATE INDEX idx_operations_level ON event_operations(log_level);
CREATE INDEX idx_operations_service ON event_operations(service);

-- Transaction Log Events
CREATE TABLE IF NOT EXISTS event_transactions_log (
    event_id INTEGER PRIMARY KEY,
    timestamp TIMESTAMP,
    event_type VARCHAR,
    order_id VARCHAR,
    customer_sk BIGINT,
    amount DOUBLE,
    status VARCHAR,
    error_code VARCHAR,
    embedding_id VARCHAR
);
CREATE INDEX idx_transactions_log_timestamp ON event_transactions_log(timestamp);
CREATE INDEX idx_transactions_log_customer ON event_transactions_log(customer_sk);
CREATE INDEX idx_transactions_log_status ON event_transactions_log(status);

-- Web Access Logs
CREATE TABLE IF NOT EXISTS event_web_access (
    event_id INTEGER PRIMARY KEY,
    timestamp TIMESTAMP,
    ip_address VARCHAR,
    http_method VARCHAR,
    url_path VARCHAR,
    http_status INTEGER,
    response_size INTEGER,
    referrer VARCHAR,
    embedding_id VARCHAR
);
CREATE INDEX idx_web_access_timestamp ON event_web_access(timestamp);
CREATE INDEX idx_web_access_status ON event_web_access(http_status);
CREATE INDEX idx_web_access_path ON event_web_access(url_path);
