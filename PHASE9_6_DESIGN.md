# Phase 9-6 — Decision Preparation Console

Goal: provide a read-only Decision Preparation Console that consolidates Phase 8 decision-preparation state and Phase 9-5 strategic options into one explainable pre-decision view.

Hard boundaries:
- Prepare / inspect / explain only.
- No decision generation.
- No automatic option selection.
- No automatic approval.
- No readiness reclassification.
- No confidence mutation.
- No risk recalculation.
- GET-only API.
- No execution, publication, budget change, policy application, or provider change.
- Human decision boundary remains intact.
- No prior tracked source modification.
- New namespace only: `executive_decision_prep_console_*`, `phase9_6_*`.

Tasks:
1 Decision Preparation Contracts
2 Decision Question View
3 Decision Context View
4 Evidence Summary View
5 Assumption View
6 Conflict / Contradiction View
7 Alternative Option View
8 Risk View
9 Expected Outcome View
10 Confidence View
11 Decision Readiness View
12 Missing Evidence / Gap View
13 Decision Preparation Checklist
14 Phase 8 Decision Preparation Adapter
15 Decision Preparation Aggregation
16 Decision Preparation Read Model
17 GET-only Decision Preparation API
18 Safety / Authority / Determinism / Regression
19 Phase 9-6 Final Gate
