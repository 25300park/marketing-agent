# Phase 10-7 — Agent Execution Context Binding

Goal: bind an ACCEPTED/RUNNING Phase 10-6 dispatch to an immutable execution context carrying complete governance lineage, runtime identity, input snapshots, evidence, gate requirements, execution mode, and integrity fingerprint.

Hard boundaries:
- Valid immutable dispatch receipt required.
- Full lineage: command, authorization, task mapping, work request, eligibility, dispatch, receipt.
- Existing agent/service/work-type only; no retargeting.
- Parameters/constraints/evidence/gates are immutable bindings.
- Execution modes limited to MOCK, SIMULATED, INTERNAL_RUNTIME.
- Provider/model/config metadata is read-only.
- Context fingerprint required.
- No lineage/authorization/target/input/gate/provider/model/secret mutation.
- No new agent, queue, or execution engine.
- No external delivery.
- Existing tracked source remains immutable.

Tasks: 1 contracts, 2 receipt intake, 3 lineage, 4 authorization, 5 task mapping, 6 work request, 7 eligibility, 8 dispatch, 9 existing agent identity, 10 target/service/work type, 11 parameter/constraint snapshots, 12 evidence, 13 gates, 14 execution metadata, 15 context fingerprint, 16 immutable record, 17 read API, 18 safety/determinism/regression, 19 final gate.
