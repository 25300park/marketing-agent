# Phase 8-3 Executive Decision Intelligence Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Restore Phase 8-3 as a deterministic, evidence-bound, read-only Executive Decision Intelligence layer on top of completed Phase 8-1 and Phase 8-2.

**Architecture:** Build focused pure-Python decision-analysis modules, append-only recommendation snapshots, lineage/determinism/safety gates, a read model and GET-only API. All outputs remain advisory and inherit no execution, approval, publishing, budget, or provider-mutation authority.

**Tech Stack:** Python 3.12, existing Flask runtime, existing Phase 8-1/8-2 contracts and stores, SHA-256 deterministic fingerprints, existing project test style (`py <test>.py`).

**Spec:** `docs/implementation/PHASE8_3_EXECUTIVE_DECISION_INTELLIGENCE_DESIGN.md`

## Global Constraints

- Mode: `INTERNAL / DERIVED / READ_ONLY_ADVISORY`
- External Delivery: `FORBIDDEN`
- Execution Authority: `NONE`
- Approval Authority: `NONE`
- Budget Authority: `NONE`
- Provider Mutation Authority: `NONE`
- Phase 7 / 8-1 / 8-2 source mutation: `FORBIDDEN`
- Missing evidence: `UNKNOWN` or `INCOMPLETE`, never zero
- Historical recommendation snapshots: append-only
- Same normalized evidence: deterministic result
- New server/queue/orchestrator/approval engine/publisher engine/execution engine: `FORBIDDEN`

---

### Task 1: Core Decision Contracts

**Files:**
- Create: `executive_decision_contracts.py`
- Create: `phase8_3_task1_test.py`

**Interfaces:**
- Produces enums/constants and validators for scope, decision type, signal, trend, relationship, risk, opportunity, readiness, recommendation state, priority, confidence.

- [ ] Write `phase8_3_task1_test.py` asserting all approved v1 enums and contract version.
- [ ] Run `py phase8_3_task1_test.py`; expect RED because module is absent.
- [ ] Implement minimal contracts and validators.
- [ ] Run test; require PASS.
- [ ] Run `git diff --check`.
- [ ] Commit: `feat: add phase8-3 executive decision contracts`

### Task 2: Decision Signal Extraction

**Files:**
- Create: `executive_decision_signals.py`
- Create: `phase8_3_task2_test.py`

**Interfaces:**
- Consumes Phase 8-2 KPI/metric evidence and Phase 8-1 health/readiness evidence.
- Produces `build_decision_signal(...) -> dict`.

- [ ] RED tests: positive/negative/neutral, missing→UNKNOWN, incomplete→INCOMPLETE, zero preserved.
- [ ] Run RED.
- [ ] Implement deterministic signal normalization and evidence references.
- [ ] Run GREEN.
- [ ] Re-run Task 1.
- [ ] Commit: `feat: add executive decision signals`

### Task 3: Trend Intelligence

**Files:**
- Create: `executive_decision_trends.py`
- Create: `phase8_3_task3_test.py`

**Interfaces:**
- Produces `evaluate_decision_trend(points, *, lineage_status, freshness_state) -> dict`.

- [ ] RED for IMPROVING/STABLE/DECLINING/VOLATILE.
- [ ] RED for insufficient points→INCOMPLETE and broken lineage→UNKNOWN.
- [ ] Implement minimal deterministic trend classification.
- [ ] GREEN + Task 1-2 regression.
- [ ] Commit: `feat: add executive decision trend analysis`

### Task 4: Relationship Analysis

**Files:**
- Create: `executive_decision_relationships.py`
- Create: `phase8_3_task4_test.py`

**Interfaces:**
- Produces `classify_relationship(left, right, *, causal_evidence=False) -> dict`.

- [ ] RED for SUPPORTS/CONTRADICTS/CORRELATED/DEPENDENT/UNKNOWN.
- [ ] Verify no causal claim without explicit causal evidence.
- [ ] Implement.
- [ ] GREEN + prior regression.
- [ ] Commit: `feat: add executive decision relationships`

### Task 5: Risk Detection

**Files:**
- Create: `executive_decision_risks.py`
- Create: `phase8_3_task5_test.py`

**Interfaces:**
- Produces `detect_decision_risks(context) -> list[dict]`.

- [ ] RED for performance decline, funnel degradation, cost inefficiency, stale evidence, lineage break, authority missing, provider health, conflict.
- [ ] RED for precedence CRITICAL > HIGH > MEDIUM > LOW.
- [ ] Implement advisory risk output only.
- [ ] GREEN + prior regression.
- [ ] Commit: `feat: add executive decision risk detection`

### Task 6: Opportunity Detection

**Files:**
- Create: `executive_decision_opportunities.py`
- Create: `phase8_3_task6_test.py`

**Interfaces:**
- Produces `detect_decision_opportunities(context) -> list[dict]`.

- [ ] RED for approved opportunity types.
- [ ] RED proving no exact spend/publish/provider-change command.
- [ ] Implement bounded advisory opportunities.
- [ ] GREEN + prior regression.
- [ ] Commit: `feat: add executive decision opportunities`

### Task 7: Policy Threshold Evaluation

**Files:**
- Create: `executive_decision_thresholds.py`
- Create: `phase8_3_task7_test.py`

**Interfaces:**
- Produces `evaluate_threshold(value, threshold_record) -> dict`.

- [ ] RED for policy version binding and comparison operators.
- [ ] RED missing threshold→UNKNOWN/INCOMPLETE.
- [ ] RED proving Phase 8-3 cannot author/mutate threshold.
- [ ] Implement.
- [ ] GREEN.
- [ ] Commit: `feat: add executive decision policy thresholds`

### Task 8: Decision Readiness

**Files:**
- Create: `executive_decision_readiness.py`
- Create: `phase8_3_task8_test.py`

**Interfaces:**
- Produces `evaluate_decision_readiness(...) -> dict`.

- [ ] RED all readiness states.
- [ ] RED precedence BLOCKED > STALE > UNKNOWN > INCOMPLETE > DEGRADED > READY.
- [ ] RED no force-ready.
- [ ] Implement.
- [ ] GREEN + regression.
- [ ] Commit: `feat: add executive decision readiness`

### Task 9: Lineage Integrity

**Files:**
- Create: `executive_decision_lineage.py`
- Create: `phase8_3_task9_test.py`

**Interfaces:**
- Produces `build_decision_lineage(...)`, `verify_decision_lineage(...)`.

- [ ] RED valid lineage.
- [ ] RED missing/broken/fingerprint mismatch.
- [ ] RED Phase 7 / 8-1 / 8-2 source immutability.
- [ ] Implement.
- [ ] GREEN.
- [ ] Commit: `feat: add executive decision lineage`

### Task 10: Recommendation Projection

**Files:**
- Create: `executive_recommendation.py`
- Create: `phase8_3_task10_test.py`

**Interfaces:**
- Produces `build_executive_recommendation(decision_context) -> dict`.

- [ ] RED REVIEW/MONITOR/DEFER/BLOCKED/INSUFFICIENT_EVIDENCE.
- [ ] RED advisory-language enforcement.
- [ ] RED missing evidence cannot become actionable review-ready recommendation.
- [ ] Implement.
- [ ] GREEN.
- [ ] Commit: `feat: add executive recommendation projection`

### Task 11: Recommendation Priority

**Files:**
- Create: `executive_recommendation_priority.py`
- Create: `phase8_3_task11_test.py`

**Interfaces:**
- Produces `classify_recommendation_priority(...) -> str`.

- [ ] RED CRITICAL/HIGH/MEDIUM/LOW/INFO.
- [ ] RED risk/readiness precedence.
- [ ] RED priority does not grant authority.
- [ ] Implement.
- [ ] GREEN.
- [ ] Commit: `feat: add executive recommendation priority`

### Task 12: Recommendation Confidence

**Files:**
- Create: `executive_recommendation_confidence.py`
- Create: `phase8_3_task12_test.py`

**Interfaces:**
- Produces `calculate_recommendation_confidence(...) -> dict`.

- [ ] RED 0.0–1.0 bounds.
- [ ] RED HIGH/MEDIUM/LOW/UNKNOWN.
- [ ] RED missing/broken evidence→UNKNOWN.
- [ ] Implement deterministic confidence.
- [ ] GREEN.
- [ ] Commit: `feat: add executive recommendation confidence`

### Task 13: Determinism

**Files:**
- Create: `executive_decision_determinism.py`
- Create: `phase8_3_task13_test.py`

**Interfaces:**
- Produces canonical normalization and `decision_fingerprint(payload) -> str`.

- [ ] RED canonical dict order.
- [ ] RED same input same SHA-256.
- [ ] RED changed evidence changes fingerprint.
- [ ] RED list order semantics preserved.
- [ ] RED no randomness/runtime drift.
- [ ] Implement.
- [ ] GREEN.
- [ ] Commit: `feat: add executive decision determinism`

### Task 14: Recommendation Snapshot

**Files:**
- Create: `executive_recommendation_snapshot.py`
- Create: `phase8_3_task14_test.py`

**Interfaces:**
- Produces append-only in-process/store-compatible snapshot operations:
  - `create_recommendation_snapshot(...)`
  - `get_recommendation_snapshot(...)`
  - `list_recommendation_snapshots(...)`

- [ ] RED deterministic snapshot ID.
- [ ] RED append-only/idempotency.
- [ ] RED mutation conflict rejection.
- [ ] RED copy isolation.
- [ ] Implement.
- [ ] GREEN.
- [ ] Commit: `feat: add executive recommendation snapshots`

### Task 15: Data Safety

**Files:**
- Create: `executive_decision_safety.py`
- Create: `phase8_3_task15_test.py`

**Interfaces:**
- Produces `validate_executive_decision_payload(payload) -> dict`.

- [ ] RED API key/token/password/credential blocks.
- [ ] RED name/email/phone and nested sensitive-field blocks.
- [ ] RED empty unsafe input→UNKNOWN/BLOCKED, not sanitize-and-promote.
- [ ] Implement recursive deterministic safety scan.
- [ ] GREEN.
- [ ] Commit: `feat: add executive decision data safety`

### Task 16: Executive Decision Read Model

**Files:**
- Create: `executive_decision_read_model.py`
- Create: `phase8_3_task16_test.py`

**Interfaces:**
- Produces:
  - `build_executive_decision_summary(...)`
  - `list_decisions_requiring_review(...)`
  - `build_risk_summary(...)`
  - `build_opportunity_summary(...)`
  - `build_readiness_distribution(...)`

- [ ] RED deterministic aggregation and ordering.
- [ ] RED response copy isolation.
- [ ] RED no upstream mutation.
- [ ] Implement.
- [ ] GREEN.
- [ ] Commit: `feat: add executive decision read model`

### Task 17: GET-only API

**Files:**
- Create: `executive_decision_api.py`
- Create: `phase8_3_task17_test.py`
- Modify: existing Flask registration point only if required by current repository pattern.

**Interfaces:**
- GET endpoints exactly as approved by the spec.

- [ ] RED GET route contracts.
- [ ] RED POST/PUT/PATCH/DELETE forbidden.
- [ ] RED execute/approve/publish/activate/budget/provider-change endpoints absent.
- [ ] Implement GET-only handlers.
- [ ] GREEN.
- [ ] Re-run Phase 8-1/8-2 API safety tests.
- [ ] Commit: `feat: add read-only executive decision API`

### Task 18: Full Phase 8-3 E2E / Regression

**Files:**
- Create: `phase8_3_task18_test.py`

**Interfaces:**
- Validates Task 1–17 as one chain.

- [ ] RED golden chain from Phase 8-2 evidence → signal → risk/opportunity → readiness → recommendation → snapshot → read model.
- [ ] RED negative paths: missing evidence, broken lineage, stale evidence, conflicting evidence, unsafe payload.
- [ ] Verify Phase 8-2 regression.
- [ ] Verify Phase 8-1 regression.
- [ ] Verify Phase 7 immutability/no authority inheritance.
- [ ] Run `git diff --check`.
- [ ] Commit: `test: add phase8-3 full e2e regression`

### Task 19: Final Gate / Completion Evidence

**Files:**
- Create: `phase8_3_final_gate_contracts.py`
- Create: `phase8_3_final_gate_store.py`
- Create: `phase8_3_final_gate_service.py`
- Create: `phase8_3_final_gate_api.py`
- Create: `phase8_3_task19_test.py`
- Create: `phase8_3_verify.py`

**Interfaces:**
- Produces immutable validation evidence and GET-only final-gate readout.
- Final markers:
  - `PHASE8_3_EXECUTIVE_DECISION_INTELLIGENCE_PASS = True`
  - `PHASE8_3_COMPLETION_READY = True`

- [ ] RED 19-domain final gate.
- [ ] RED fail-closed when any required task evidence missing.
- [ ] RED zero new execution/approval/publishing/budget/provider authority.
- [ ] Implement immutable final-gate evidence.
- [ ] Run all Task 1–19 tests.
- [ ] Run `py phase8_3_verify.py`.
- [ ] Run Phase 8-2 full reconciliation/regression.
- [ ] Run Phase 8-1 full reconciliation/regression.
- [ ] Run `git diff --check`.
- [ ] Require both final markers True.
- [ ] Commit: `feat: close phase8-3 executive decision intelligence`

## Final Verification Command Set

```bash
py phase8_3_task1_test.py
py phase8_3_task2_test.py
py phase8_3_task3_test.py
py phase8_3_task4_test.py
py phase8_3_task5_test.py
py phase8_3_task6_test.py
py phase8_3_task7_test.py
py phase8_3_task8_test.py
py phase8_3_task9_test.py
py phase8_3_task10_test.py
py phase8_3_task11_test.py
py phase8_3_task12_test.py
py phase8_3_task13_test.py
py phase8_3_task14_test.py
py phase8_3_task15_test.py
py phase8_3_task16_test.py
py phase8_3_task17_test.py
py phase8_3_task18_test.py
py phase8_3_task19_test.py
py phase8_3_verify.py
git diff --check
```

## Self-Review

- Spec coverage: all 19 final-gate domains mapped to Tasks 1–19.
- Placeholder scan: no TBD/TODO implementation placeholders.
- Type/interface consistency: decision → readiness → recommendation → snapshot → read-model chain uses stable interfaces.
- Authority boundary: no task introduces execute/approve/publish/activate/budget/provider mutation.
- Regression boundary: Phase 8-1, Phase 8-2, and Phase 7 immutability explicitly required before closure.
