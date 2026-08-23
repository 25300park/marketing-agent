# Phase 10-4 — Runtime Work Request Builder

Goal: consume VALID Phase 10-3 task mappings and produce immutable canonical runtime work requests that are structurally READY for later dispatch-eligibility evaluation, without dispatching anything.

Hard boundaries:
- Work Request READY does not authorize dispatch.
- Valid task mapping and authorization lineage required.
- Existing work types, agents, services, gates, and dependencies only.
- Parameter/constraint/precondition/evidence/gate/dependency snapshots are immutable.
- Canonical idempotency required; duplicate requests blocked.
- Work request record immutable.
- No runtime dispatch, direct agent execution, authorization creation/mutation, mapping mutation, agent mutation, gate approval/bypass, new agent/work type/queue, external delivery, budget/provider/secret mutation.
- Existing tracked source remains immutable.

Tasks: 1 contracts, 2 mapping intake, 3 lineage, 4 request identity, 5 work type binding, 6 agent/service binding, 7 parameter snapshot, 8 constraint snapshot, 9 precondition snapshot, 10 evidence snapshot, 11 gate snapshot, 12 dependency snapshot, 13 idempotency, 14 readiness, 15 immutable record, 16 duplicate/conflict detection, 17 read API, 18 safety/determinism/regression, 19 final gate.
