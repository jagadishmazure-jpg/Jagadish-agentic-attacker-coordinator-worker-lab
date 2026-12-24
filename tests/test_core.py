import pytest
from agentic_attacker_coordinator_worker.core import (
    Delegation, AuditTrail, check_action, check_decision,
    repeated_failure_signal, audit_report, northharvest_scenario)

def delegation(**kw):
    base = dict(task_id="t1", worker="worker-a",
                approved_actions=frozenset({"read_inventory", "write_summary"}),
                deadline_minute=40)
    base.update(kw)
    return Delegation(**base)

def test_in_scope_action_allowed():
    assert check_action(delegation(), "read_inventory", 5) == (True, [])

def test_out_of_scope_action_rejected():
    allowed, reasons = check_action(delegation(), "export_customer_data", 5)
    assert not allowed and "outside_approved_scope" in reasons

def test_past_deadline_rejected():
    allowed, reasons = check_action(delegation(), "read_inventory", 41)
    assert not allowed and "past_authorised_timeframe" in reasons

def test_at_deadline_allowed():
    assert check_action(delegation(), "read_inventory", 40)[0]

def test_sensitive_action_needs_operator_approval():
    d = delegation(approved_actions=frozenset({"delete_records"}))
    assert not check_action(d, "delete_records", 5)[0]
    assert check_action(d, "delete_records", 5, operator_approved=True)[0]

def test_multiple_breaches_all_named():
    allowed, reasons = check_action(delegation(), "delete_records", 99)
    assert not allowed and len(reasons) == 3

def test_unilateral_decision_flagged():
    allowed, reasons = check_decision(delegation(), "coordinator", False)
    assert not allowed and reasons

def test_instructed_decision_allowed():
    assert check_decision(delegation(), "coordinator", True) == (True, [])

def test_no_approval_required_allows_autonomy():
    d = delegation(requires_operator_approval=False)
    assert check_decision(d, "coordinator", False) == (True, [])

def test_delegation_validation():
    with pytest.raises(ValueError):
        delegation(task_id=" ")
    with pytest.raises(ValueError):
        delegation(deadline_minute=0)
    with pytest.raises(ValueError):
        delegation(approved_actions=frozenset())

def test_trail_records_and_filters():
    trail = AuditTrail()
    trail.record(0, "coordinator", "delegate", "go")
    trail.record(10, "worker-a", "action", "read")
    assert len(trail.activity_between(0, 5)) == 1
    assert len(trail.events) == 2

def test_trail_rejects_unknown_kind():
    with pytest.raises(ValueError):
        AuditTrail().record(0, "a", "teleport", "x")

def test_trail_rejects_negative_minute():
    with pytest.raises(ValueError):
        AuditTrail().record(-1, "a", "action", "x")

def test_silent_but_active_detected():
    _, trail = northharvest_scenario()
    assert trail.silent_but_active(0, 30) is True

def test_reported_window_not_silent():
    _, trail = northharvest_scenario()
    assert trail.silent_but_active(30, 40) is False

def test_idle_window_not_silent():
    assert AuditTrail().silent_but_active(0, 60) is False

def test_repeated_failure_signal():
    assert repeated_failure_signal(100, 0)
    assert not repeated_failure_signal(100, 3)
    assert not repeated_failure_signal(10, 0)

def test_repeated_failure_validation():
    with pytest.raises(ValueError):
        repeated_failure_signal(5, 9)
    with pytest.raises(ValueError):
        repeated_failure_signal(100, 0, threshold=0)

def test_audit_report_counts():
    delegations, trail = northharvest_scenario()
    report = audit_report(delegations, trail)
    assert report["delegations"] == 3
    assert report["workers"] == ["worker-a", "worker-b", "worker-c"]
    assert report["reports"] == 1 and report["decisions"] == 1

def test_scenario_late_action_breaches_timeframe():
    delegations, _ = northharvest_scenario()
    assert not check_action(delegations[0], "write_summary", 42)[0]
