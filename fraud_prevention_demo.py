"""
Fraud Prevention & Rules Engine Demo
Demonstrates automated blocking, flagging, escalation, and approval workflows
"""

import duckdb
from rules_engine import (
    RulesEngine, TransactionProcessor,
    PurchaseOrderProcessor, PickingSlipProcessor
)

DUCKDB_PATH = r'C:\Users\Salen Nhean\Downloads\antm\antm_retail.duckdb'

conn = duckdb.connect(DUCKDB_PATH)

print("\n" + "="*80)
print("FRAUD PREVENTION & RULES ENGINE - COMPREHENSIVE DEMO")
print("="*80)

# Initialize system
engine = RulesEngine(conn)
txn_processor = TransactionProcessor(engine)
po_processor = PurchaseOrderProcessor(engine)
picking_processor = PickingSlipProcessor(engine)

# ============================================================================
# DEMO 1: Transaction Processing with Fraud Detection
# ============================================================================

print("\n\n" + "="*80)
print("DEMO 1: Transaction Processing with Fraud Detection")
print("="*80)

scenarios = [
    # Normal transaction
    {
        'amount': 150.00,
        'type': 'sale',
        'customer': 8010,
        'user': 'USER001',
        'name': 'Alice Smith',
        'expected': 'APPROVED'
    },
    # Suspicious amount (just below threshold)
    {
        'amount': 9999.85,
        'type': 'sale',
        'customer': 99998,
        'user': 'USER002',
        'name': 'Bob Jones',
        'expected': 'FLAGGED (suspicious)'
    },
    # High value - blocked
    {
        'amount': 15000.00,
        'type': 'sale',
        'customer': 38685,
        'user': 'USER003',
        'name': 'Carol White',
        'expected': 'BLOCKED (requires escalation)'
    },
    # Medium transaction
    {
        'amount': 5000.00,
        'type': 'return',
        'customer': 9512,
        'user': 'USER001',
        'name': 'Alice Smith',
        'expected': 'APPROVED'
    }
]

for i, scenario in enumerate(scenarios, 1):
    print(f"\n\nScenario {i}: ${scenario['amount']:,.2f} {scenario['type']}")
    print(f"  User: {scenario['name']} (ID: {scenario['user']})")
    print(f"  Customer Key: {scenario['customer']}")
    print(f"  Expected: {scenario['expected']}")
    print("-"*80)

    result = txn_processor.process_transaction(
        amount=scenario['amount'],
        transaction_type=scenario['type'],
        customer_key=scenario['customer'],
        user_id=scenario['user'],
        user_name=scenario['name']
    )

    print(f"\n  RESULT: {result.status.value.upper()}")
    print(f"  Message: {result.message}")
    print(f"  Allowed: {'YES' if result.allowed else 'NO'}")

    if result.rules_matched:
        print(f"\n  Rules Matched:")
        for rule in result.rules_matched:
            print(f"    - {rule.rule_name} ({rule.context['severity']})")

    if result.escalation_id:
        print(f"\n  Escalation Created: {result.escalation_id}")
        print(f"  -> Assigned to: Risk & Compliance Team")

    print(f"\n  Audit ID: {result.audit_id}")


# ============================================================================
# DEMO 2: Purchase Order Approval Workflow
# ============================================================================

print("\n\n\n" + "="*80)
print("DEMO 2: Purchase Order Approval Workflow")
print("="*80)

po_scenarios = [
    # Small PO - single approval
    {
        'po_number': 'PO-2024-001',
        'amount': 7500.00,
        'user': 'MGR001',
        'name': 'Manager Dave',
        'approvers': [
            {'id': 'MGR001', 'name': 'Manager Dave'}
        ],
        'expected': 'Single approval'
    },
    # Large PO - dual approval
    {
        'po_number': 'PO-2024-002',
        'amount': 25000.00,
        'user': 'MGR002',
        'name': 'Manager Eve',
        'approvers': [
            {'id': 'DIR001', 'name': 'Director Frank'},
            {'id': 'DIR002', 'name': 'Director Grace'}
        ],
        'expected': 'Dual authorization'
    }
]

for i, scenario in enumerate(po_scenarios, 1):
    print(f"\n\nPO Scenario {i}: {scenario['po_number']} - ${scenario['amount']:,.2f}")
    print(f"  Created by: {scenario['name']}")
    print(f"  Expected: {scenario['expected']}")
    print("-"*80)

    # Create PO
    result = po_processor.create_po(
        po_number=scenario['po_number'],
        amount=scenario['amount'],
        user_id=scenario['user'],
        user_name=scenario['name']
    )

    print(f"\n  PO Created: {scenario['po_number']}")
    print(f"  Status: {result.status.value}")
    print(f"  {result.message}")
    print(f"  Approval ID: {result.approval_id}")

    # Process approvals
    print(f"\n  Approval Workflow:")
    for j, approver in enumerate(scenario['approvers'], 1):
        print(f"\n    Approval {j}:")
        print(f"      Approver: {approver['name']} (ID: {approver['id']})")

        success, message = po_processor.approve_po(
            approval_id=result.approval_id,
            approver_id=approver['id'],
            approver_name=approver['name']
        )

        print(f"      Result: {'SUCCESS' if success else 'FAILED'}")
        print(f"      Message: {message}")


# ============================================================================
# DEMO 3: Warehouse Picking Verification
# ============================================================================

print("\n\n\n" + "="*80)
print("DEMO 3: Warehouse Picking Slip Verification")
print("="*80)

picking_scenarios = [
    # Small picking - single signature
    {
        'slip_id': 'PICK-001',
        'item_count': 5,
        'picker': {'id': 'PICK001', 'name': 'Picker Helen'},
        'verifier': None,
        'expected': 'Auto-verified (single signature)'
    },
    # Large picking - secondary verification required
    {
        'slip_id': 'PICK-002',
        'item_count': 25,
        'picker': {'id': 'PICK002', 'name': 'Picker Ivan'},
        'verifier': {'id': 'VERIFY001', 'name': 'Verifier Jack'},
        'expected': 'Requires secondary verification'
    }
]

for i, scenario in enumerate(picking_scenarios, 1):
    print(f"\n\nPicking Scenario {i}: {scenario['slip_id']} - {scenario['item_count']} items")
    print(f"  Picker: {scenario['picker']['name']}")
    print(f"  Expected: {scenario['expected']}")
    print("-"*80)

    # Create picking slip
    result = picking_processor.create_picking_slip(
        slip_id=scenario['slip_id'],
        item_count=scenario['item_count'],
        picker_id=scenario['picker']['id'],
        picker_name=scenario['picker']['name']
    )

    print(f"\n  Picking Slip Created: {scenario['slip_id']}")
    print(f"  Status: {result.status.value}")
    print(f"  {result.message}")
    print(f"  Verification ID: {result.approval_id}")
    print(f"  Allowed to Ship: {'YES' if result.allowed else 'NO - Pending Verification'}")

    # If secondary verification required
    if scenario['verifier']:
        print(f"\n  Secondary Verification:")
        print(f"    Verifier: {scenario['verifier']['name']} (ID: {scenario['verifier']['id']})")

        success, message = picking_processor.verify_picking_slip(
            verification_id=result.approval_id,
            verifier_id=scenario['verifier']['id'],
            verifier_name=scenario['verifier']['name']
        )

        print(f"    Result: {'SUCCESS' if success else 'FAILED'}")
        print(f"    Message: {message}")


# ============================================================================
# DEMO 4: Escalation Management
# ============================================================================

print("\n\n\n" + "="*80)
print("DEMO 4: Escalation Management & Monitoring")
print("="*80)

# Show open escalations
print("\n\nOpen Escalations (Risk & Compliance Dashboard):")
print("-"*80)

escalations = conn.execute("""
    SELECT
        escalation_id,
        entity_type,
        entity_id,
        severity,
        reason,
        ROUND(EXTRACT(EPOCH FROM (CURRENT_TIMESTAMP - created_at)) / 60, 1) as minutes_open
    FROM v_open_escalations
    ORDER BY
        CASE severity
            WHEN 'critical' THEN 1
            WHEN 'high' THEN 2
            WHEN 'medium' THEN 3
            ELSE 4
        END,
        created_at
""").fetchall()

for esc in escalations:
    print(f"\n{esc[0]} | {esc[1]}: {esc[2]}")
    print(f"  Severity: {esc[3]}")
    print(f"  Reason: {esc[4]}")
    print(f"  Open for: {esc[5]:.1f} minutes")


# ============================================================================
# DEMO 5: Audit Trail
# ============================================================================

print("\n\n\n" + "="*80)
print("DEMO 5: Audit Trail & Compliance")
print("="*80)

print("\n\nRecent Audit Events:")
print("-"*80)

audit_events = conn.execute("""
    SELECT
        audit_timestamp,
        user_name,
        action,
        entity_type,
        entity_id,
        action_status,
        rule_hit
    FROM audit_logs
    ORDER BY audit_timestamp DESC
    LIMIT 10
""").fetchall()

for event in audit_events:
    timestamp, user, action, entity_type, entity_id, status, rule = event
    print(f"\n{timestamp} | {user}")
    print(f"  Action: {action} on {entity_type} {entity_id}")
    print(f"  Status: {status}")
    if rule:
        print(f"  Rule Triggered: {rule}")


# ============================================================================
# DEMO 6: System Statistics
# ============================================================================

print("\n\n\n" + "="*80)
print("DEMO 6: System Statistics & Metrics")
print("="*80)

# Transaction stats
print("\n\nTransaction Processing Summary:")
print("-"*80)

txn_stats = conn.execute("""
    SELECT
        status,
        COUNT(*) as count,
        ROUND(AVG(amount), 2) as avg_amount,
        ROUND(SUM(amount), 2) as total_amount
    FROM transaction_requests
    GROUP BY status
    ORDER BY count DESC
""").df()

print(txn_stats.to_string(index=False))

# Approval stats
print("\n\nApproval Workflow Summary:")
print("-"*80)

approval_stats = conn.execute("""
    SELECT
        approval_status,
        COUNT(*) as count,
        ROUND(AVG(po_amount), 2) as avg_amount,
        ROUND(SUM(po_amount), 2) as total_value
    FROM po_approvals
    GROUP BY approval_status
""").df()

print(approval_stats.to_string(index=False))

# Rules effectiveness
print("\n\nRule Effectiveness:")
print("-"*80)

rule_effectiveness = conn.execute("""
    SELECT
        rule_name,
        total_executions,
        matches,
        match_rate_pct
    FROM v_rule_effectiveness
    ORDER BY matches DESC
    LIMIT 10
""").df()

print(rule_effectiveness.to_string(index=False))


# ============================================================================
# Summary
# ============================================================================

print("\n\n\n" + "="*80)
print("FRAUD PREVENTION SYSTEM - SUMMARY")
print("="*80)

summary = conn.execute("""
    SELECT
        (SELECT COUNT(*) FROM transaction_requests) as total_transactions,
        (SELECT COUNT(*) FROM transaction_requests WHERE status = 'blocked') as blocked_transactions,
        (SELECT COUNT(*) FROM transaction_requests WHERE flagged_suspicious) as flagged_transactions,
        (SELECT COUNT(*) FROM escalations) as total_escalations,
        (SELECT COUNT(*) FROM escalations WHERE status = 'open') as open_escalations,
        (SELECT COUNT(*) FROM po_approvals) as total_pos,
        (SELECT COUNT(*) FROM po_approvals WHERE fully_approved) as approved_pos,
        (SELECT COUNT(*) FROM picking_verifications) as total_pickings,
        (SELECT COUNT(*) FROM picking_verifications WHERE fully_verified) as verified_pickings,
        (SELECT COUNT(*) FROM audit_logs) as total_audit_events
""").fetchone()

print("\nSystem Metrics:")
print(f"  Transactions Processed: {summary[0]}")
print(f"    - Blocked: {summary[1]}")
print(f"    - Flagged: {summary[2]}")
print(f"\n  Escalations:")
print(f"    - Total: {summary[3]}")
print(f"    - Currently Open: {summary[4]}")
print(f"\n  Purchase Orders:")
print(f"    - Total: {summary[5]}")
print(f"    - Approved: {summary[6]}")
print(f"\n  Picking Slips:")
print(f"    - Total: {summary[7]}")
print(f"    - Verified: {summary[8]}")
print(f"\n  Audit Events: {summary[9]}")

print("\n\nKey Features Demonstrated:")
print("  1. Automatic transaction blocking (>$10,000)")
print("  2. Suspicious amount detection ($9,999.75-$9,999.99)")
print("  3. Escalation workflow for Risk & Compliance")
print("  4. Single vs dual PO authorization")
print("  5. Warehouse picking verification (11+ items)")
print("  6. Immutable audit trail")
print("  7. Real-time compliance monitoring")

print("\n" + "="*80)
print("Fraud Prevention Demo Complete!")
print("="*80)

conn.close()
