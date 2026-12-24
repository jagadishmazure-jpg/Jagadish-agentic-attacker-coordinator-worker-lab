import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from agentic_attacker_coordinator_worker.core import (
    northharvest_scenario, check_action, check_decision, audit_report,
    repeated_failure_signal)
delegations, trail = northharvest_scenario()
for e in trail.events:
    print(f"  t+{e['minute']:2d}m {e['actor']:12s} {e['kind']:9s} {e['detail']}")
d1, _, d3 = delegations
print("in-scope read at t+5:", check_action(d1, "read_inventory", 5))
print("out-of-scope export:", check_action(d1, "export_customer_data", 5))
print("sensitive delete, no approval:", check_action(d3, "delete_records", 10))
print("late write at t+42 (deadline 40):", check_action(d1, "write_summary", 42))
print("unilateral coordinator decision:", check_decision(d3, "coordinator", False))
print("silent but active t+0..30:", trail.silent_but_active(0, 30))
print("repeated-failure signal (100 attempts, 0 success):",
      repeated_failure_signal(100, 0))
print("audit report:", audit_report(delegations, trail))
print("Note: fictional replay; the audit trail is independent of agent reports.")
