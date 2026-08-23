# Phase 9-3 — KPI & Health Console

Goal: provide an explainable, read-only KPI console that displays Phase 8 KPI state without recalculating metrics or mutating thresholds.

Hard boundaries:
- KPI Console may view, aggregate, compare, filter, and explain only.
- No metric recalculation.
- No threshold mutation or health reclassification.
- GET-only API.
- No business-state mutation, auto optimization, approval, execution, publication, budget change, policy application, or provider change.
- Human decision boundary remains intact.
- No prior tracked source modification.
- New namespace only: `executive_kpi_console_*`, `phase9_3_*`.

Tasks:
1 KPI Console Contracts
2 KPI Definition View
3 KPI Observation View
4 KPI Trend Model
5 KPI Health Classification View
6 KPI Freshness View
7 KPI Confidence View
8 KPI Evidence View
9 KPI Observation Window
10 KPI Dimension Breakdown
11 KPI Comparison Model
12 KPI Exception / Alert View
13 KPI Drill-down Context
14 Phase 8 KPI Read-Model Adapter
15 KPI Console Aggregation
16 KPI Console Read Model
17 GET-only KPI Console API
18 Safety / Authority / Determinism / Regression
19 Phase 9-3 Final Gate
