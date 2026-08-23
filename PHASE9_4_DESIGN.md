# Phase 9-4 — Advisory & Recommendation Console

Goal: provide an explainable, read-only Advisory & Recommendation Console that surfaces Phase 8 recommendation state, priority, confidence, risk, expected benefit, constraints, evidence, historical similar cases, contradictions, comparisons, and review-state preparation without recalculation or execution authority.

Hard boundaries:
- Review / compare / explain only.
- No recommendation recalculation.
- No priority mutation.
- No confidence mutation.
- GET-only API.
- No automatic approval, execution, publication, budget change, policy application, or provider change.
- Human-decision boundary remains intact.
- No prior tracked source modification.
- New namespace only: `executive_advisory_console_*`, `phase9_4_*`.

Tasks:
1 Advisory Console Contracts
2 Advisory Summary View
3 Recommendation Detail View
4 Priority View
5 Confidence View
6 Risk View
7 Expected Benefit View
8 Constraint View
9 Evidence View
10 Historical Similar Case View
11 Contradiction / Conflict View
12 Advisory Comparison Model
13 Advisory Review State
14 Phase 8 Advisory Read-Model Adapter
15 Advisory Console Aggregation
16 Advisory Console Read Model
17 GET-only Advisory Console API
18 Safety / Authority / Determinism / Regression
19 Phase 9-4 Final Gate
