# Phase 10-5 — Runtime Dispatch Eligibility

Goal: re-evaluate an immutable READY Phase 10-4 runtime work request immediately before dispatch and produce an immutable eligibility decision, without dispatching any agent work.

Hard boundaries:
- Work Request READY does not imply Dispatch ELIGIBLE.
- ELIGIBLE does not mean DISPATCHED.
- Recheck current authorization, allowlisted work type, existing agent, availability, compatibility, parameter/constraint integrity, preconditions, dependencies, evidence, gate timing/readiness, and idempotency.
- AVAILABLE is the only eligible availability state.
- Gate timing distinguishes PRE_DISPATCH, POST_EXECUTION, PRE_PUBLISH.
- Duplicate dispatch blocked if request/key is already DISPATCHED/RUNNING/SUCCEEDED.
- Eligibility record immutable.
- No runtime dispatch, direct agent execution, authorization creation/mutation, work-request/task-mapping/agent mutation, gate approval/bypass, new agent/work type/queue, auto retry, external delivery, budget/provider/secret mutation.
- Existing tracked source remains immutable.

Tasks: 1 contracts, 2 intake, 3 request state, 4 authorization freshness, 5 work type recheck, 6 existing agent recheck, 7 availability, 8 compatibility, 9 parameter integrity, 10 constraint integrity, 11 preconditions, 12 dependencies, 13 evidence, 14 gate readiness, 15 idempotency, 16 eligibility decision, 17 read API, 18 safety/determinism/regression, 19 final gate.
