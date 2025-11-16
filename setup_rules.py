"""
Initialize Fraud Prevention Rules
Populates the rules table with fraud detection and compliance rules
"""

import duckdb
import json

DUCKDB_PATH = r'C:\Users\Salen Nhean\Downloads\antm\antm_retail.duckdb'

conn = duckdb.connect(DUCKDB_PATH)

print("="*80)
print("Fraud Prevention Rules - Initial Setup")
print("="*80)

# Clear existing rules
conn.execute("DELETE FROM rules")

rules = [
    # TRANSACTION RULES
    {
        'rule_id': 'RULE-TXN-001',
        'rule_name': 'Block High Value Transactions',
        'rule_type': 'transaction',
        'category': 'fraud_prevention',
        'priority': 10,
        'condition_field': 'amount',
        'condition_operator': 'gt',
        'condition_value': '10000',
        'action': 'block',
        'action_params': json.dumps({'notify': 'risk_team', 'require_escalation': True}),
        'description': 'Any transaction > $10,000 must be escalated to Risk & Compliance',
        'enabled': True,
        'severity': 'critical',
        'created_by': 'system'
    },
    {
        'rule_id': 'RULE-TXN-002',
        'rule_name': 'Flag Suspicious Amount Range',
        'rule_type': 'transaction',
        'category': 'fraud_prevention',
        'priority': 20,
        'condition_field': 'amount',
        'condition_operator': 'between',
        'condition_value': '9999.75,9999.99',
        'action': 'flag',
        'action_params': json.dumps({'review_type': 'enhanced', 'require_risk_confirmation': True}),
        'description': 'Transactions in [$9,999.75, $9,999.99] flagged as suspicious (threshold avoidance)',
        'enabled': True,
        'severity': 'high',
        'created_by': 'system'
    },

    # PURCHASE ORDER RULES
    {
        'rule_id': 'RULE-PO-001',
        'rule_name': 'Single Approval for Small POs',
        'rule_type': 'purchase_order',
        'category': 'compliance',
        'priority': 30,
        'condition_field': 'amount',
        'condition_operator': 'lte',
        'condition_value': '10000',
        'action': 'require_approval',
        'action_params': json.dumps({'required_approvals': 1, 'approval_level': 'manager'}),
        'description': 'PO <= $10,000 requires single authorized signature',
        'enabled': True,
        'severity': 'medium',
        'created_by': 'system'
    },
    {
        'rule_id': 'RULE-PO-002',
        'rule_name': 'Dual Authorization for Large POs',
        'rule_type': 'purchase_order',
        'category': 'compliance',
        'priority': 25,
        'condition_field': 'amount',
        'condition_operator': 'gt',
        'condition_value': '10000',
        'action': 'require_approval',
        'action_params': json.dumps({'required_approvals': 2, 'approval_level': 'director'}),
        'description': 'PO > $10,000 requires dual authorization (two approver signatures)',
        'enabled': True,
        'severity': 'critical',
        'created_by': 'system'
    },

    # WAREHOUSE PICKING RULES
    {
        'rule_id': 'RULE-PICK-001',
        'rule_name': 'Single Signature for Small Pickings',
        'rule_type': 'picking_slip',
        'category': 'operational',
        'priority': 40,
        'condition_field': 'item_count',
        'condition_operator': 'lte',
        'condition_value': '10',
        'action': 'require_approval',
        'action_params': json.dumps({'required_verifications': 1}),
        'description': 'Picking slip with <= 10 items requires single pickup signature',
        'enabled': True,
        'severity': 'low',
        'created_by': 'system'
    },
    {
        'rule_id': 'RULE-PICK-002',
        'rule_name': 'Secondary Verification for Large Pickings',
        'rule_type': 'picking_slip',
        'category': 'operational',
        'priority': 35,
        'condition_field': 'item_count',
        'condition_operator': 'gte',
        'condition_value': '11',
        'action': 'require_approval',
        'action_params': json.dumps({'required_verifications': 2, 'verify_accuracy': True}),
        'description': 'Picking slip with >= 11 items requires secondary verification',
        'enabled': True,
        'severity': 'medium',
        'created_by': 'system'
    }
]

# Insert rules
for rule in rules:
    conn.execute("""
        INSERT INTO rules
        (rule_id, rule_name, rule_type, category, priority,
         condition_field, condition_operator, condition_value,
         action, action_params, description, enabled, severity, created_by)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, [
        rule['rule_id'], rule['rule_name'], rule['rule_type'], rule['category'], rule['priority'],
        rule['condition_field'], rule['condition_operator'], rule['condition_value'],
        rule['action'], rule['action_params'], rule['description'], rule['enabled'],
        rule['severity'], rule['created_by']
    ])

print(f"\nInstalled {len(rules)} fraud prevention rules:")
print()

# Display rules
for rule in rules:
    print(f"{rule['rule_id']}: {rule['rule_name']}")
    print(f"  Type: {rule['rule_type']} | Severity: {rule['severity']}")
    print(f"  Condition: {rule['condition_field']} {rule['condition_operator']} {rule['condition_value']}")
    print(f"  Action: {rule['action']}")
    print(f"  Description: {rule['description']}")
    print()

# Show summary
summary = conn.execute("""
    SELECT
        rule_type,
        category,
        COUNT(*) as rule_count
    FROM rules
    WHERE enabled = TRUE
    GROUP BY rule_type, category
    ORDER BY rule_type, category
""").df()

print("\nRules Summary:")
print(summary.to_string(index=False))

print("\n" + "="*80)
print("Rules installation complete!")
print("="*80)

conn.close()
