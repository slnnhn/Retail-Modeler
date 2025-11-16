"""
Fraud Prevention & Rules Engine
Enforces business rules, fraud detection, and compliance requirements
Implements automated blocking, flagging, escalation, and approval workflows
"""

import duckdb
import uuid
import json
from datetime import datetime
from typing import Dict, List, Tuple, Any, Optional
from dataclasses import dataclass
from enum import Enum

# Configuration
DUCKDB_PATH = r'C:\Users\Salen Nhean\Downloads\antm\antm_retail.duckdb'

# Initialize
print("Initializing Rules Engine...")
conn = duckdb.connect(DUCKDB_PATH)


class RuleAction(Enum):
    BLOCK = "block"
    FLAG = "flag"
    ESCALATE = "escalate"
    REQUIRE_APPROVAL = "require_approval"
    NOTIFY = "notify"


class ActionStatus(Enum):
    SUCCESS = "success"
    BLOCKED = "blocked"
    FLAGGED = "flagged"
    ESCALATED = "escalated"
    REQUIRES_APPROVAL = "requires_approval"


@dataclass
class RuleMatch:
    rule_id: str
    rule_name: str
    action: RuleAction
    matched: bool
    context: Dict[str, Any]


@dataclass
class ProcessingResult:
    allowed: bool
    status: ActionStatus
    message: str
    rules_matched: List[RuleMatch]
    audit_id: str
    escalation_id: Optional[str] = None
    approval_id: Optional[str] = None


# ============================================================================
# RULES ENGINE CORE
# ============================================================================

class RulesEngine:
    """Core rules engine for evaluating and enforcing business rules"""

    def __init__(self, db_conn):
        self.conn = db_conn
        self.rules_cache = {}
        self.load_rules()

    def load_rules(self):
        """Load all active rules into memory"""
        rules = self.conn.execute("""
            SELECT
                rule_id, rule_name, rule_type, category,
                condition_field, condition_operator, condition_value,
                action, action_params, description, severity, priority
            FROM rules
            WHERE enabled = TRUE
            ORDER BY priority ASC
        """).fetchall()

        self.rules_cache = {}
        for rule in rules:
            rule_id = rule[0]
            self.rules_cache[rule_id] = {
                'rule_id': rule_id,
                'rule_name': rule[1],
                'rule_type': rule[2],
                'category': rule[3],
                'condition_field': rule[4],
                'condition_operator': rule[5],
                'condition_value': rule[6],
                'action': rule[7],
                'action_params': json.loads(rule[8]) if rule[8] else {},
                'description': rule[9],
                'severity': rule[10],
                'priority': rule[11]
            }

        print(f"Loaded {len(self.rules_cache)} active rules")

    def evaluate_condition(self, rule: Dict, entity: Dict) -> bool:
        """Evaluate if a rule's condition matches the entity"""
        field = rule['condition_field']
        operator = rule['condition_operator']
        threshold = rule['condition_value']

        if field not in entity:
            return False

        value = entity[field]

        try:
            # Evaluate based on operator
            if operator == 'gt':
                threshold_val = float(threshold)
                return value > threshold_val
            elif operator == 'gte':
                threshold_val = float(threshold)
                return value >= threshold_val
            elif operator == 'lt':
                threshold_val = float(threshold)
                return value < threshold_val
            elif operator == 'lte':
                threshold_val = float(threshold)
                return value <= threshold_val
            elif operator == 'eq':
                threshold_val = float(threshold)
                return value == threshold_val
            elif operator == 'between':
                # Parse range: "low,high"
                parts = [p.strip() for p in threshold.split(',')]
                low = float(parts[0])
                high = float(parts[1])
                return low <= value <= high
            elif operator == 'in':
                allowed_values = [v.strip() for v in threshold.split(',')]
                return str(value) in allowed_values
            else:
                return False

        except Exception as e:
            print(f"Error evaluating condition for {field} {operator} {threshold}: {e}")
            return False

    def evaluate_rules(self, entity_type: str, entity: Dict) -> List[RuleMatch]:
        """Evaluate all applicable rules for an entity"""
        matches = []

        for rule_id, rule in self.rules_cache.items():
            if rule['rule_type'] != entity_type and rule['rule_type'] != 'general':
                continue

            matched = self.evaluate_condition(rule, entity)

            matches.append(RuleMatch(
                rule_id=rule_id,
                rule_name=rule['rule_name'],
                action=RuleAction(rule['action']),
                matched=matched,
                context={
                    'description': rule['description'],
                    'severity': rule['severity'],
                    'action_params': rule['action_params']
                }
            ))

            # Log rule execution
            self.log_rule_execution(
                rule_id=rule_id,
                entity_type=entity_type,
                entity_id=entity.get('id', 'unknown'),
                matched=matched,
                action=rule['action'] if matched else None,
                context=entity
            )

        return [m for m in matches if m.matched]

    def log_rule_execution(self, rule_id: str, entity_type: str, entity_id: str,
                          matched: bool, action: Optional[str], context: Dict):
        """Log rule execution for audit and analytics"""
        execution_id = f"EXEC-{uuid.uuid4().hex[:12]}"

        self.conn.execute("""
            INSERT INTO rule_executions
            (execution_id, rule_id, entity_type, entity_id, rule_matched, action_taken, context)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, [
            execution_id, rule_id, entity_type, entity_id,
            matched, action, json.dumps(context)
        ])


# ============================================================================
# AUDIT TRAIL
# ============================================================================

def create_audit_log(user_id: str, user_name: str, action: str,
                    entity_type: str, entity_id: str, status: str,
                    payload: Dict, rule_hit: Optional[str] = None,
                    escalation_id: Optional[str] = None) -> str:
    """Create immutable audit log entry"""
    audit_id = f"AUDIT-{uuid.uuid4().hex[:12]}"

    conn.execute("""
        INSERT INTO audit_logs
        (audit_id, user_id, user_name, action, entity_type, entity_id,
         action_status, rule_hit, payload, escalation_id)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, [
        audit_id, user_id, user_name, action, entity_type, entity_id,
        status, rule_hit, json.dumps(payload), escalation_id
    ])

    return audit_id


# ============================================================================
# TRANSACTION PROCESSOR
# ============================================================================

class TransactionProcessor:
    """Process transactions with fraud prevention rules"""

    def __init__(self, rules_engine: RulesEngine):
        self.engine = rules_engine
        self.conn = rules_engine.conn

    def process_transaction(self, amount: float, transaction_type: str,
                           customer_key: int, user_id: str, user_name: str) -> ProcessingResult:
        """Process a transaction request with rule enforcement"""

        request_id = f"TXN-{uuid.uuid4().hex[:8]}"

        entity = {
            'id': request_id,
            'amount': amount,
            'transaction_type': transaction_type,
            'customer_key': customer_key
        }

        # Evaluate rules
        matched_rules = self.engine.evaluate_rules('transaction', entity)

        # Determine action
        allowed = True
        status = ActionStatus.SUCCESS
        message = "Transaction approved"
        escalation_id = None
        flagged_suspicious = False
        requires_escalation = False

        for match in matched_rules:
            if match.action == RuleAction.BLOCK:
                allowed = False
                status = ActionStatus.BLOCKED
                message = f"Transaction BLOCKED: {match.context['description']}"
                requires_escalation = True

            elif match.action == RuleAction.ESCALATE:
                allowed = False
                status = ActionStatus.ESCALATED
                message = f"Transaction requires escalation: {match.context['description']}"
                requires_escalation = True

            elif match.action == RuleAction.FLAG:
                flagged_suspicious = True
                status = ActionStatus.FLAGGED
                message = f"Transaction flagged for review: {match.context['description']}"

        # Create escalation if needed
        if requires_escalation:
            escalation_id = self.create_escalation(
                entity_type='transaction',
                entity_id=request_id,
                reason=message,
                rule_triggered=matched_rules[0].rule_name if matched_rules else None,
                severity=matched_rules[0].context['severity'] if matched_rules else 'medium',
                context=entity
            )

        # Store transaction request
        self.conn.execute("""
            INSERT INTO transaction_requests
            (request_id, transaction_type, amount, customer_key,
             status, requires_escalation, flagged_suspicious, escalation_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, [
            request_id, transaction_type, amount, customer_key,
            status.value, requires_escalation, flagged_suspicious, escalation_id
        ])

        # Create audit log
        audit_id = create_audit_log(
            user_id=user_id,
            user_name=user_name,
            action='create_transaction',
            entity_type='transaction',
            entity_id=request_id,
            status=status.value,
            payload=entity,
            rule_hit=matched_rules[0].rule_id if matched_rules else None,
            escalation_id=escalation_id
        )

        return ProcessingResult(
            allowed=allowed,
            status=status,
            message=message,
            rules_matched=matched_rules,
            audit_id=audit_id,
            escalation_id=escalation_id
        )

    def create_escalation(self, entity_type: str, entity_id: str, reason: str,
                         rule_triggered: Optional[str], severity: str, context: Dict) -> str:
        """Create an escalation ticket for Risk & Compliance"""
        escalation_id = f"ESC-{uuid.uuid4().hex[:8]}"

        self.conn.execute("""
            INSERT INTO escalations
            (escalation_id, entity_type, entity_id, severity, category,
             reason, rule_triggered, context)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, [
            escalation_id, entity_type, entity_id, severity, 'fraud_prevention',
            reason, rule_triggered, json.dumps(context)
        ])

        return escalation_id


# ============================================================================
# PURCHASE ORDER PROCESSOR
# ============================================================================

class PurchaseOrderProcessor:
    """Process purchase orders with approval workflow"""

    def __init__(self, rules_engine: RulesEngine):
        self.engine = rules_engine
        self.conn = rules_engine.conn

    def create_po(self, po_number: str, amount: float, user_id: str, user_name: str) -> ProcessingResult:
        """Create a purchase order with appropriate approval requirements"""

        entity = {
            'id': po_number,
            'amount': amount
        }

        # Evaluate rules
        matched_rules = self.engine.evaluate_rules('purchase_order', entity)

        # Determine approval requirements
        required_approvals = 1 if amount <= 10000 else 2

        approval_id = f"APPROVAL-{uuid.uuid4().hex[:8]}"

        # Create approval workflow
        self.conn.execute("""
            INSERT INTO po_approvals
            (approval_id, po_number, po_amount, required_approvals)
            VALUES (?, ?, ?, ?)
        """, [approval_id, po_number, amount, required_approvals])

        message = f"PO created - requires {required_approvals} approval(s)"
        status = ActionStatus.REQUIRES_APPROVAL

        # Create audit log
        audit_id = create_audit_log(
            user_id=user_id,
            user_name=user_name,
            action='create_po',
            entity_type='purchase_order',
            entity_id=po_number,
            status=status.value,
            payload=entity,
            rule_hit=matched_rules[0].rule_id if matched_rules else None
        )

        return ProcessingResult(
            allowed=False,  # Not allowed until approved
            status=status,
            message=message,
            rules_matched=matched_rules,
            audit_id=audit_id,
            approval_id=approval_id
        )

    def approve_po(self, approval_id: str, approver_id: str, approver_name: str) -> Tuple[bool, str]:
        """Record PO approval"""

        # Get current approval state
        approval = self.conn.execute("""
            SELECT
                po_number, po_amount, required_approvals, current_approvals,
                approver_1_id, approver_2_id
            FROM po_approvals
            WHERE approval_id = ?
        """, [approval_id]).fetchone()

        if not approval:
            return False, "Approval ID not found"

        po_number, po_amount, required, current, approver1, approver2 = approval

        # Check if already fully approved
        if current >= required:
            return False, "PO already fully approved"

        # Check for duplicate approver
        if approver_id in [approver1, approver2]:
            return False, "Approver has already approved this PO"

        # Record approval
        if current == 0:
            # First approval
            self.conn.execute("""
                UPDATE po_approvals
                SET approver_1_id = ?,
                    approver_1_name = ?,
                    approver_1_timestamp = CURRENT_TIMESTAMP,
                    current_approvals = 1
                WHERE approval_id = ?
            """, [approver_id, approver_name, approval_id])
            message = f"First approval recorded for PO {po_number}"

        else:
            # Second approval
            self.conn.execute("""
                UPDATE po_approvals
                SET approver_2_id = ?,
                    approver_2_name = ?,
                    approver_2_timestamp = CURRENT_TIMESTAMP,
                    current_approvals = 2,
                    approval_status = 'approved',
                    fully_approved = TRUE,
                    completed_at = CURRENT_TIMESTAMP
                WHERE approval_id = ?
            """, [approver_id, approver_name, approval_id])
            message = f"PO {po_number} FULLY APPROVED - ready for execution"

        # Audit log
        create_audit_log(
            user_id=approver_id,
            user_name=approver_name,
            action='approve_po',
            entity_type='purchase_order',
            entity_id=po_number,
            status='success',
            payload={'approval_id': approval_id, 'po_amount': po_amount}
        )

        return True, message


# ============================================================================
# WAREHOUSE PICKING PROCESSOR
# ============================================================================

class PickingSlipProcessor:
    """Process warehouse picking slips with verification requirements"""

    def __init__(self, rules_engine: RulesEngine):
        self.engine = rules_engine
        self.conn = rules_engine.conn

    def create_picking_slip(self, slip_id: str, item_count: int,
                           picker_id: str, picker_name: str) -> ProcessingResult:
        """Create picking slip with appropriate verification requirements"""

        entity = {
            'id': slip_id,
            'item_count': item_count
        }

        # Evaluate rules
        matched_rules = self.engine.evaluate_rules('picking_slip', entity)

        # Determine verification requirements
        requires_secondary = item_count >= 11

        verification_id = f"VERIFY-{uuid.uuid4().hex[:8]}"

        # Create verification workflow
        self.conn.execute("""
            INSERT INTO picking_verifications
            (verification_id, picking_slip_id, item_count, requires_secondary,
             primary_picker_id, primary_picker_name, primary_timestamp)
            VALUES (?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        """, [verification_id, slip_id, item_count, requires_secondary,
              picker_id, picker_name])

        if requires_secondary:
            message = f"Picking slip created - requires secondary verification ({item_count} items)"
            status = ActionStatus.REQUIRES_APPROVAL
            allowed = False
        else:
            # Auto-approve for ≤10 items
            self.conn.execute("""
                UPDATE picking_verifications
                SET verification_status = 'verified',
                    fully_verified = TRUE,
                    completed_at = CURRENT_TIMESTAMP
                WHERE verification_id = ?
            """, [verification_id])
            message = f"Picking slip verified - single signature OK ({item_count} items)"
            status = ActionStatus.SUCCESS
            allowed = True

        # Audit log
        audit_id = create_audit_log(
            user_id=picker_id,
            user_name=picker_name,
            action='create_picking_slip',
            entity_type='picking_slip',
            entity_id=slip_id,
            status=status.value,
            payload=entity,
            rule_hit=matched_rules[0].rule_id if matched_rules else None
        )

        return ProcessingResult(
            allowed=allowed,
            status=status,
            message=message,
            rules_matched=matched_rules,
            audit_id=audit_id,
            approval_id=verification_id
        )

    def verify_picking_slip(self, verification_id: str, verifier_id: str, verifier_name: str) -> Tuple[bool, str]:
        """Record secondary verification"""

        # Check if verification exists and needs secondary
        verification = self.conn.execute("""
            SELECT picking_slip_id, item_count, requires_secondary, fully_verified
            FROM picking_verifications
            WHERE verification_id = ?
        """, [verification_id]).fetchone()

        if not verification:
            return False, "Verification ID not found"

        slip_id, item_count, requires_secondary, fully_verified = verification

        if not requires_secondary:
            return False, "This picking slip does not require secondary verification"

        if fully_verified:
            return False, "Picking slip already fully verified"

        # Record secondary verification
        self.conn.execute("""
            UPDATE picking_verifications
            SET secondary_verifier_id = ?,
                secondary_verifier_name = ?,
                secondary_timestamp = CURRENT_TIMESTAMP,
                verification_status = 'verified',
                fully_verified = TRUE,
                completed_at = CURRENT_TIMESTAMP
            WHERE verification_id = ?
        """, [verifier_id, verifier_name, verification_id])

        # Audit log
        create_audit_log(
            user_id=verifier_id,
            user_name=verifier_name,
            action='verify_picking_slip',
            entity_type='picking_slip',
            entity_id=slip_id,
            status='success',
            payload={'verification_id': verification_id, 'item_count': item_count}
        )

        return True, f"Picking slip {slip_id} FULLY VERIFIED"


# ============================================================================
# INITIALIZE SYSTEM
# ============================================================================

if __name__ == "__main__":
    print("\n" + "="*80)
    print("Rules Engine & Fraud Prevention System - Initialization")
    print("="*80)

    # Create rules engine
    engine = RulesEngine(conn)

    print("\nSystem ready!")
    print("- TransactionProcessor: Fraud detection and escalation")
    print("- PurchaseOrderProcessor: Dual authorization workflow")
    print("- PickingSlipProcessor: Verification requirements")

    conn.close()
