-- Fraud Prevention & Rules Engine
-- Implements hard rules for transaction blocking, PO approvals, and warehouse verification
-- Comprehensive audit trail for compliance

-- ============================================================================
-- RULES ENGINE TABLES
-- ============================================================================

-- Declarative Rules Configuration
CREATE TABLE IF NOT EXISTS rules (
    rule_id VARCHAR PRIMARY KEY,
    rule_name VARCHAR NOT NULL,
    rule_type VARCHAR NOT NULL,  -- transaction, purchase_order, picking_slip, general
    category VARCHAR,  -- fraud_prevention, compliance, operational
    priority INTEGER DEFAULT 100,  -- Lower = higher priority

    -- Condition (evaluated as SQL WHERE clause)
    condition_field VARCHAR,  -- amount, item_count, etc.
    condition_operator VARCHAR,  -- gt, gte, lt, lte, eq, between, in
    condition_value VARCHAR,  -- threshold value(s)

    -- Action to take
    action VARCHAR NOT NULL,  -- block, flag, escalate, require_approval, notify
    action_params JSON,  -- Additional parameters for action

    -- Rule metadata
    description TEXT,
    enabled BOOLEAN DEFAULT TRUE,
    severity VARCHAR DEFAULT 'medium',  -- critical, high, medium, low

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    created_by VARCHAR
);

-- Rule Execution History
CREATE TABLE IF NOT EXISTS rule_executions (
    execution_id VARCHAR PRIMARY KEY,
    rule_id VARCHAR,
    entity_type VARCHAR,  -- transaction, po, picking_slip
    entity_id VARCHAR,

    rule_matched BOOLEAN,
    action_taken VARCHAR,
    execution_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    context JSON,  -- Full context of evaluation

    FOREIGN KEY (rule_id) REFERENCES rules(rule_id)
);

CREATE INDEX idx_rule_exec_entity ON rule_executions(entity_type, entity_id);
CREATE INDEX idx_rule_exec_timestamp ON rule_executions(execution_timestamp);


-- ============================================================================
-- AUDIT & COMPLIANCE TABLES
-- ============================================================================

-- Immutable Audit Log (append-only)
CREATE TABLE IF NOT EXISTS audit_logs (
    audit_id VARCHAR PRIMARY KEY,
    audit_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    -- Who/What/Where
    user_id VARCHAR,
    user_name VARCHAR,
    user_role VARCHAR,
    session_id VARCHAR,
    ip_address VARCHAR,

    -- Action details
    action VARCHAR NOT NULL,  -- create, update, delete, approve, reject, block, flag
    entity_type VARCHAR NOT NULL,  -- transaction, po, picking_slip, customer
    entity_id VARCHAR NOT NULL,

    -- What happened
    action_status VARCHAR,  -- success, blocked, flagged, escalated, failed
    rule_hit VARCHAR,  -- Which rule triggered (if any)

    -- Full context (immutable record)
    payload JSON,
    before_state JSON,
    after_state JSON,

    -- Compliance fields
    compliance_note TEXT,
    escalation_id VARCHAR,
    risk_score DOUBLE
);

CREATE INDEX idx_audit_timestamp ON audit_logs(audit_timestamp);
CREATE INDEX idx_audit_user ON audit_logs(user_id);
CREATE INDEX idx_audit_entity ON audit_logs(entity_type, entity_id);
CREATE INDEX idx_audit_action ON audit_logs(action);
CREATE INDEX idx_audit_rule ON audit_logs(rule_hit);


-- ============================================================================
-- TRANSACTION PROCESSING TABLES
-- ============================================================================

-- Transaction Requests (before approval)
CREATE TABLE IF NOT EXISTS transaction_requests (
    request_id VARCHAR PRIMARY KEY,
    request_timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    -- Transaction details
    transaction_type VARCHAR,  -- sale, return, transfer, adjustment
    amount DOUBLE NOT NULL,
    currency VARCHAR DEFAULT 'USD',

    -- Parties involved
    customer_key BIGINT,
    customer_id VARCHAR,
    store_id VARCHAR,
    employee_id VARCHAR,

    -- Status and workflow
    status VARCHAR DEFAULT 'pending',  -- pending, approved, blocked, escalated, completed
    requires_escalation BOOLEAN DEFAULT FALSE,
    flagged_suspicious BOOLEAN DEFAULT FALSE,

    -- Risk assessment
    risk_score DOUBLE,
    fraud_indicators JSON,

    -- Approval workflow
    approved_by VARCHAR,
    approved_at TIMESTAMP,
    rejection_reason TEXT,

    -- Linked entities
    escalation_id VARCHAR,
    audit_id VARCHAR
);

CREATE INDEX idx_txn_req_status ON transaction_requests(status);
CREATE INDEX idx_txn_req_amount ON transaction_requests(amount);
CREATE INDEX idx_txn_req_timestamp ON transaction_requests(request_timestamp);


-- Escalation Tickets
CREATE TABLE IF NOT EXISTS escalations (
    escalation_id VARCHAR PRIMARY KEY,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    entity_type VARCHAR NOT NULL,
    entity_id VARCHAR NOT NULL,

    severity VARCHAR DEFAULT 'medium',  -- critical, high, medium, low
    category VARCHAR,  -- fraud_prevention, compliance, operational

    reason TEXT NOT NULL,
    rule_triggered VARCHAR,

    -- Assignment
    assigned_to VARCHAR,  -- Risk & Compliance team member
    assigned_at TIMESTAMP,

    -- Resolution
    status VARCHAR DEFAULT 'open',  -- open, in_review, approved, rejected, closed
    resolved_by VARCHAR,
    resolved_at TIMESTAMP,
    resolution_note TEXT,

    -- Linked data
    context JSON
);

CREATE INDEX idx_escalation_status ON escalations(status);
CREATE INDEX idx_escalation_entity ON escalations(entity_type, entity_id);
CREATE INDEX idx_escalation_assigned ON escalations(assigned_to);


-- ============================================================================
-- PURCHASE ORDER APPROVAL SYSTEM
-- ============================================================================

-- PO Approval Workflow
CREATE TABLE IF NOT EXISTS po_approvals (
    approval_id VARCHAR PRIMARY KEY,
    po_number VARCHAR NOT NULL,
    po_amount DOUBLE NOT NULL,

    -- Approval requirements
    required_approvals INTEGER,  -- 1 for ≤10k, 2 for >10k
    current_approvals INTEGER DEFAULT 0,

    -- Approval records
    approver_1_id VARCHAR,
    approver_1_name VARCHAR,
    approver_1_timestamp TIMESTAMP,

    approver_2_id VARCHAR,
    approver_2_name VARCHAR,
    approver_2_timestamp TIMESTAMP,

    -- Status
    approval_status VARCHAR DEFAULT 'pending',  -- pending, partial, approved, rejected
    fully_approved BOOLEAN DEFAULT FALSE,

    -- Metadata
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP,

    notes TEXT
);

CREATE INDEX idx_po_approval_number ON po_approvals(po_number);
CREATE INDEX idx_po_approval_status ON po_approvals(approval_status);


-- ============================================================================
-- WAREHOUSE VERIFICATION SYSTEM
-- ============================================================================

-- Picking Slip Verification
CREATE TABLE IF NOT EXISTS picking_verifications (
    verification_id VARCHAR PRIMARY KEY,
    picking_slip_id VARCHAR NOT NULL,
    item_count INTEGER NOT NULL,

    -- Verification requirements
    requires_secondary BOOLEAN,  -- TRUE if ≥11 items

    -- Verification records
    primary_picker_id VARCHAR,
    primary_picker_name VARCHAR,
    primary_timestamp TIMESTAMP,

    secondary_verifier_id VARCHAR,
    secondary_verifier_name VARCHAR,
    secondary_timestamp TIMESTAMP,

    -- Status
    verification_status VARCHAR DEFAULT 'pending',  -- pending, verified, rejected
    fully_verified BOOLEAN DEFAULT FALSE,

    -- Discrepancies
    discrepancy_found BOOLEAN DEFAULT FALSE,
    discrepancy_details TEXT,

    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP
);

CREATE INDEX idx_picking_verification_slip ON picking_verifications(picking_slip_id);
CREATE INDEX idx_picking_verification_status ON picking_verifications(verification_status);


-- ============================================================================
-- FRAUD DETECTION INDICATORS
-- ============================================================================

-- Suspicious Activity Patterns
CREATE TABLE IF NOT EXISTS suspicious_activities (
    activity_id VARCHAR PRIMARY KEY,
    detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

    pattern_type VARCHAR,  -- just_below_threshold, rapid_succession, unusual_amount, etc.

    entity_type VARCHAR,
    entity_id VARCHAR,

    -- Detection details
    indicator_score DOUBLE,  -- 0-1, higher = more suspicious
    indicators JSON,  -- List of specific red flags

    -- Investigation
    investigated BOOLEAN DEFAULT FALSE,
    investigated_by VARCHAR,
    investigated_at TIMESTAMP,

    outcome VARCHAR,  -- legitimate, fraud_confirmed, needs_review
    outcome_notes TEXT,

    -- Actions taken
    actions_taken JSON
);

CREATE INDEX idx_suspicious_timestamp ON suspicious_activities(detected_at);
CREATE INDEX idx_suspicious_entity ON suspicious_activities(entity_type, entity_id);
CREATE INDEX idx_suspicious_investigated ON suspicious_activities(investigated);


-- ============================================================================
-- VIEWS FOR MONITORING & REPORTING
-- ============================================================================

-- Real-time Escalations Dashboard
CREATE OR REPLACE VIEW v_open_escalations AS
SELECT
    e.escalation_id,
    e.created_at,
    e.entity_type,
    e.entity_id,
    e.severity,
    e.category,
    e.reason,
    e.assigned_to,
    e.status,

    -- Time metrics
    EXTRACT(EPOCH FROM (CURRENT_TIMESTAMP - e.created_at)) / 3600 as hours_open,

    -- Context
    e.context
FROM escalations e
WHERE e.status IN ('open', 'in_review')
ORDER BY
    CASE e.severity
        WHEN 'critical' THEN 1
        WHEN 'high' THEN 2
        WHEN 'medium' THEN 3
        ELSE 4
    END,
    e.created_at;


-- Pending Approvals Summary
CREATE OR REPLACE VIEW v_pending_approvals AS
SELECT
    po.approval_id,
    po.po_number,
    po.po_amount,
    po.required_approvals,
    po.current_approvals,
    po.approval_status,

    -- Time pending
    EXTRACT(EPOCH FROM (CURRENT_TIMESTAMP - po.created_at)) / 3600 as hours_pending,

    -- Approvers
    po.approver_1_name,
    po.approver_2_name
FROM po_approvals po
WHERE po.approval_status IN ('pending', 'partial')
ORDER BY po.po_amount DESC;


-- Suspicious Activity Report
CREATE OR REPLACE VIEW v_suspicious_activity_summary AS
SELECT
    DATE_TRUNC('day', detected_at) as date,
    pattern_type,
    COUNT(*) as incident_count,
    AVG(indicator_score) as avg_score,
    COUNT(CASE WHEN investigated THEN 1 END) as investigated_count,
    COUNT(CASE WHEN outcome = 'fraud_confirmed' THEN 1 END) as confirmed_fraud_count
FROM suspicious_activities
GROUP BY DATE_TRUNC('day', detected_at), pattern_type
ORDER BY date DESC, incident_count DESC;


-- Audit Log Summary
CREATE OR REPLACE VIEW v_audit_summary AS
SELECT
    DATE_TRUNC('hour', audit_timestamp) as hour,
    action,
    entity_type,
    action_status,
    COUNT(*) as event_count,
    COUNT(DISTINCT user_id) as unique_users
FROM audit_logs
GROUP BY DATE_TRUNC('hour', audit_timestamp), action, entity_type, action_status
ORDER BY hour DESC;


-- Rule Effectiveness Metrics
CREATE OR REPLACE VIEW v_rule_effectiveness AS
SELECT
    r.rule_id,
    r.rule_name,
    r.rule_type,
    r.action,
    COUNT(re.execution_id) as total_executions,
    COUNT(CASE WHEN re.rule_matched THEN 1 END) as matches,
    ROUND(COUNT(CASE WHEN re.rule_matched THEN 1 END)::DOUBLE / NULLIF(COUNT(re.execution_id), 0) * 100, 2) as match_rate_pct
FROM rules r
LEFT JOIN rule_executions re ON r.rule_id = re.rule_id
WHERE r.enabled = TRUE
GROUP BY r.rule_id, r.rule_name, r.rule_type, r.action
ORDER BY matches DESC;
