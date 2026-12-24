import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from agentic_attacker_coordinator_worker.core import (
    northharvest_scenario, check_action, check_decision, repeated_failure_signal)
delegations, trail = northharvest_scenario()
d1, _, d3 = delegations
assert check_action(d1, "read_inventory", 5) == (True, [])
assert check_action(d1, "export_customer_data", 5)[0] is False
assert "sensitive_action_without_operator_approval" in check_action(d3, "delete_records", 10)[1]
assert "past_authorised_timeframe" in check_action(d1, "write_summary", 42)[1]
assert check_decision(d3, "coordinator", False)[0] is False
assert trail.silent_but_active(0, 30) is True
assert repeated_failure_signal(100, 0) is True
print("PASS coordinator-worker gate: scope, timeframe, approval, and silence checks hold")
