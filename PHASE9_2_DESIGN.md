# Phase 9-2 — Executive Dashboard

Goal: build the first Executive Operations Console dashboard read layer above Phase 9-1, aggregating Phase 8/9-1 read models into health, alert, decision, advisory, outcome, corrective-action, governance, and evidence-freshness views.

Hard boundaries:
- Dashboard aggregation must not recalculate business metrics.
- Dashboard read model must not mutate business state.
- GET-only API.
- No automatic approval, execution, publication, budget change, policy application, or provider change.
- Human-decision boundary remains intact.
- No prior tracked source modification.
- New namespace only: `executive_dashboard_*`, `phase9_2_*`.

Tasks:
1 Dashboard Contracts
2 Dashboard Summary Model
3 Company Health Card
4 Marketing Health Card
5 Campaign Health Summary
6 Lead Quality Summary
7 Financial Efficiency Summary
8 Critical Alert Feed
9 Pending Decision Queue
10 Advisory Priority Queue
11 Outcome Review Queue
12 Corrective Action Queue
13 Governance Status Summary
14 Evidence Freshness Summary
15 Dashboard Aggregation Service
16 Dashboard Read Model
17 GET-only Dashboard API
18 Safety / Authority / Determinism / Regression
19 Phase 9-2 Final Gate
