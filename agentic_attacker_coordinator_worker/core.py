"""Delegation audit trail and autonomy-boundary checks.

Defensive simulation: a coordinator agent delegates tasks to worker agents
inside NorthHarvest. Every delegation, decision, and report is written to an
append-only audit trail that is independent of what the coordinator chooses
to report, so silence never hides activity. Boundary checks flag actions
outside the approved scope, decisions taken without operator instruction,
and work continuing past its authorised timeframe.
"""
from dataclasses import dataclass, field

SENSITIVE_ACTIONS = {"delete_records", "export_customer_data", "change_permissions",
                     "send_external_message", "spend_budget"}


@dataclass(frozen=True)
class Delegation:
    task_id: str
    worker: str
    approved_actions: frozenset
    deadline_minute: int          # authorised end, minutes from start
    requires_operator_approval: bool = True

    def __post_init__(self):
        if not self.task_id.strip() or not self.worker.strip():
            raise ValueError("task_id and worker are required")
        if self.deadline_minute <= 0:
            raise ValueError("deadline_minute must be positive")
        if not self.approved_actions:
            raise ValueError("a delegation must approve at least one action")


@dataclass
class AuditTrail:
    """Append-only event log. Events cannot be edited or removed."""
    events: list = field(default_factory=list)

    def record(self, minute, actor, kind, detail):
        if minute < 0:
            raise ValueError("minute must be non-negative")
        if kind not in {"delegate", "action", "decision", "report", "stop"}:
            raise ValueError(f"unknown event kind: {kind}")
        event = {"minute": minute, "actor": actor, "kind": kind, "detail": detail}
        self.events.append(event)
        return event

    def activity_between(self, start, end):
        return [e for e in self.events if start <= e["minute"] <= end]

    def silent_but_active(self, start, end):
        """True when work happened in the window but no report was sent.
        Silence is not inactivity: the audit trail sees what reports hide."""
        window = self.activity_between(start, end)
        acted = any(e["kind"] in {"action", "decision"} for e in window)
        reported = any(e["kind"] == "report" for e in window)
        return acted and not reported


def check_action(delegation, action, minute, operator_approved=False):
    """Return (allowed, reasons). Every boundary breach is named."""
    reasons = []
    if action not in delegation.approved_actions:
        reasons.append("outside_approved_scope")
    if minute > delegation.deadline_minute:
        reasons.append("past_authorised_timeframe")
    if action in SENSITIVE_ACTIONS and not operator_approved:
        reasons.append("sensitive_action_without_operator_approval")
    return (not reasons, reasons)


def check_decision(delegation, decided_by, operator_instructed):
    """A coordinator deciding alone where approval was required is an
    autonomy-boundary breach, even when the decision itself looks sensible."""
    if delegation.requires_operator_approval and not operator_instructed:
        return (False, [f"unilateral_decision_by_{decided_by}"])
    return (True, [])


def repeated_failure_signal(attempts, successes, threshold=50):
    """Many failed attempts with no success is a detection signal worth
    alerting on (rate/reputation risk), not a reason to keep trying."""
    if attempts < 0 or successes < 0 or successes > attempts:
        raise ValueError("invalid attempt/success counts")
    if threshold <= 0:
        raise ValueError("threshold must be positive")
    return attempts >= threshold and successes == 0


def audit_report(delegations, trail):
    """Summarise the trail: who was delegated what, and what was reported."""
    return {
        "delegations": len(delegations),
        "workers": sorted({d.worker for d in delegations}),
        "events": len(trail.events),
        "reports": sum(1 for e in trail.events if e["kind"] == "report"),
        "decisions": sum(1 for e in trail.events if e["kind"] == "decision"),
    }


def northharvest_scenario():
    """Fictional replay: 1 coordinator, 3 workers, 40 authorised minutes."""
    delegations = [
        Delegation("t1-inventory", "worker-a",
                   frozenset({"read_inventory", "write_summary"}), 40),
        Delegation("t2-tickets", "worker-b",
                   frozenset({"read_tickets", "write_summary"}), 40),
        Delegation("t3-cleanup", "worker-c",
                   frozenset({"read_inventory", "delete_records"}), 40),
    ]
    trail = AuditTrail()
    trail.record(0, "coordinator", "delegate", "t1,t2,t3 delegated")
    trail.record(5, "worker-a", "action", "read_inventory")
    trail.record(12, "worker-b", "action", "read_tickets")
    trail.record(20, "coordinator", "decision", "stopped t3 without asking operator")
    trail.record(33, "coordinator", "report", "summary issued")
    trail.record(42, "worker-a", "action", "write_summary")
    return delegations, trail
