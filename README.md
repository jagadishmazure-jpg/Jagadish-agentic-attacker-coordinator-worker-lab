# Jagadish-agentic-attacker-coordinator-worker-lab

By Aventure Cloud

## Coordinator-Worker Delegation: Audit Trail and Autonomy Boundaries

A defensive model of coordinator/worker agent delegation at NorthHarvest: every delegation, action, decision, and report lands in an append-only audit trail independent of what the coordinator chooses to report. Boundary checks reject actions outside the approved scope, work past the authorised timeframe, sensitive actions without operator approval, and unilateral coordinator decisions. Silence is not inactivity: the trail detects windows where work happened but nothing was reported, and repeated failures with no success raise a detection signal.

All data is fictional (NorthHarvest) and offline. Standard library only;
no keys, no live services, no live systems are contacted or probed.

## Run it

```bash
python3 scripts/demo.py
python3 scripts/eval_gate.py
uv run --with pytest python -m pytest -q
```

The demo prints the real behaviour of the code. The evaluation gate checks
that behaviour and prints PASS only when every check holds.

## Layout

- `agentic_attacker_coordinator_worker/core.py` — the implementation
- `tests/test_core.py` — the test suite
- `scripts/demo.py` — runnable demonstration
- `scripts/eval_gate.py` — evaluation gate

## Honest limits

A deterministic simulation of supplied delegation records. It runs no agents and contacts no systems. Reported coordination patterns from public reporting are teaching inputs for the defensive checks, not a description of any live system.
