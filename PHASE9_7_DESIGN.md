# Phase 9-7 — Human Decision Console

Goal: provide the first controlled write surface in Phase 9 for recording human decisions while preserving strict separation between decision recording and execution.

Hard boundaries:
- Human origin required.
- Authorized role required.
- Decision evidence required.
- No automatic decision.
- No automatic approval.
- No automatic option selection.
- No execution instruction or execution authority.
- Human decision record is immutable after creation.
- GET for context/read operations; POST only for a human decision record.
- No publication, budget change, policy application, provider change, or marketing execution.
- No prior tracked source modification.
- New namespace only: `executive_human_decision_console_*`, `phase9_7_*`.

Tasks:
1 Human Decision Console Contracts
2 Decision Case View
3 Decision Authority View
4 Selected Option View
5 Rejected Option View
6 Decision Rationale View
7 Decision Evidence Binding
8 Expected Outcome Binding
9 Review Date / Follow-up View
10 Human Decision State
11 Decision Confirmation Checklist
12 Decision Consistency Validation
13 Decision Accountability View
14 Phase 8 Human Decision Adapter
15 Human Decision Console Aggregation
16 Human Decision Read Model
17 Human Decision Recording API
18 Safety / Authority / Determinism / Regression
19 Phase 9-7 Final Gate
