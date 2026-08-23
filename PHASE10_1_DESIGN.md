# Phase 10-1 — Runtime Integration Contracts

Goal: define the canonical contract boundary between Phase 9 Executive Control Plane and the existing Marketing Agent runtime without dispatching real work.

Hard boundaries:
- Contract-only. No actual runtime dispatch.
- No new agent.
- No duplicate engine, queue, QA, CEO approval, or publisher approval system.
- Runtime requests must bind to authorized Phase 9 lineage.
- Work types and agents are allowlisted.
- Parameters, constraints, preconditions, evidence, and idempotency required.
- Existing QA, CEO approval, and Publisher gates are reused by binding only.
- No authorization, QA, CEO, or Publisher bypass.
- No arbitrary command, raw Python, or raw shell.
- No external publish/delivery.
- No real budget, provider, or secret mutation.
- External delivery flag is always false in Phase 10-1.
- Existing tracked source remains immutable.

Tasks:
1 Runtime Integration Contract Version
2 Runtime Work Request Contract
3 Runtime Work Type Registry
4 Executive Decision Lineage Contract
5 Human Authorization Binding
6 Agent Target Contract
7 Runtime Parameter Contract
8 Runtime Constraint Contract
9 Runtime Preconditions Contract
10 Runtime Evidence Contract
11 Runtime Idempotency Contract
12 Runtime Dispatch Eligibility
13 Runtime Result Contract
14 Runtime Failure Contract
15 Existing Approval Gate Binding
16 Existing Publisher Gate Binding
17 Runtime API Contract
18 Safety / Authority / Determinism
19 Phase 10-1 Final Gate
