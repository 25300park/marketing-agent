# Phase 8-3 — Executive Decision Intelligence Design Spec

**Project:** MRHOMES Marketing Agent
**Phase:** 8-3 — Executive Decision Intelligence
**Status:** PROPOSED / READY FOR IMPLEMENTATION
**Mode:** INTERNAL / DERIVED / READ_ONLY_ADVISORY
**External Delivery:** FORBIDDEN
**Execution Authority:** NONE
**Approval Authority:** NONE
**Budget Authority:** NONE
**Provider Mutation Authority:** NONE

## 1. Objective

Phase 8-3 converts the already-derived Executive Intelligence (Phase 8-1) and Executive KPI Intelligence (Phase 8-2) into a deterministic, evidence-bound, read-only decision-support layer for CEO/CMO review.

Core question:

> Given the current executive signals, trends, risks, opportunities, and KPI evidence, what decision items deserve human review, how urgent are they, how confident is the evidence, and what supporting lineage must be shown?

Phase 8-3 does **not** execute, approve, publish, activate, change budget, change providers, alter campaigns, or mutate upstream Phase 7 / Phase 8-1 / Phase 8-2 state.

## 2. Architecture

Phase 7 Governed Learning / Optimization Evidence
→ Phase 8-1 Executive Intelligence
→ Phase 8-2 Executive KPI Intelligence
→ Phase 8-3 Executive Decision Intelligence

Internal flow:

Executive KPI / Health / Readiness evidence
→ Decision Signals
→ Trend Analysis
→ Relationship Analysis
→ Risk Detection
→ Opportunity Detection
→ Threshold Evaluation
→ Decision Readiness
→ Recommendation Projection
→ Priority / Confidence
→ Immutable Recommendation Snapshot
→ Executive Decision Read Model / GET API
→ Final Gate

## 3. Global Invariants

1. Read-only/advisory only.
2. No new execution authority.
3. No new approval authority.
4. No budget mutation.
5. No provider activation/change.
6. No publication/delivery.
7. No campaign mutation.
8. Phase 7 / 8-1 / 8-2 upstream evidence is immutable.
9. Missing evidence is UNKNOWN/INCOMPLETE, never zero.
10. Historical recommendation snapshots are append-only.
11. Same normalized evidence produces deterministic results.
12. No secrets or unnecessary PII.
13. No automatic promotion to READY.
14. No synthetic repair of missing lineage.
15. Every recommendation must carry explicit evidence references and lineage.
16. Human review remains authoritative.

## 4. Version

`EXECUTIVE_DECISION_INTELLIGENCE/v1`

Sub-contract versions:

- `EXECUTIVE_DECISION_SIGNAL/v1`
- `EXECUTIVE_DECISION_TREND/v1`
- `EXECUTIVE_DECISION_RELATIONSHIP/v1`
- `EXECUTIVE_DECISION_RISK/v1`
- `EXECUTIVE_DECISION_OPPORTUNITY/v1`
- `EXECUTIVE_DECISION_THRESHOLD/v1`
- `EXECUTIVE_DECISION_READINESS/v1`
- `EXECUTIVE_RECOMMENDATION/v1`
- `EXECUTIVE_RECOMMENDATION_SNAPSHOT/v1`

## 5. Decision Item Contract

Required fields:

- `decision_id`
- `scope_type`
- `scope_id`
- `decision_type`
- `title`
- `summary`
- `signal_refs`
- `risk_refs`
- `opportunity_refs`
- `evidence_refs`
- `lineage_refs`
- `readiness`
- `priority`
- `confidence`
- `recommended_human_action`
- `authority_required`
- `created_at`
- `version`

Allowed `scope_type`:

- `PORTFOLIO`
- `CAMPAIGN`
- `CHANNEL`
- `CONTENT`
- `FUNNEL`
- `COST`
- `PROVIDER`

## 6. Decision Types

Initial v1:

- `PERFORMANCE_REVIEW`
- `FUNNEL_REVIEW`
- `COST_REVIEW`
- `CHANNEL_REVIEW`
- `CONTENT_REVIEW`
- `RISK_REVIEW`
- `OPPORTUNITY_REVIEW`
- `DATA_QUALITY_REVIEW`
- `AUTHORITY_REVIEW`
- `PROVIDER_REVIEW`

Decision types are review categories only, not executable commands.

## 7. Signal Model

Signal states:

- `POSITIVE`
- `NEGATIVE`
- `NEUTRAL`
- `UNKNOWN`
- `INCOMPLETE`

Signal fields:

- `signal_id`
- `signal_type`
- `scope_type`
- `scope_id`
- `state`
- `value`
- `baseline_value`
- `delta`
- `source_refs`
- `freshness`
- `confidence`
- `observed_at`

A missing source must produce `UNKNOWN` or `INCOMPLETE`; it must never produce a fabricated neutral/zero signal.

## 8. Trend Model

Trend states:

- `IMPROVING`
- `STABLE`
- `DECLINING`
- `VOLATILE`
- `UNKNOWN`
- `INCOMPLETE`

Trend evaluation is deterministic and evidence-window bound.

Rules:

- fewer than required comparable points → `INCOMPLETE`
- broken lineage → `UNKNOWN`
- stale evidence may produce a trend value but decision readiness cannot become READY solely from stale data
- no external benchmark inference

## 9. Relationship Model

Relationship types:

- `SUPPORTS`
- `CONTRADICTS`
- `CORRELATED`
- `DEPENDENT`
- `UNKNOWN`

Relationships are explanatory only. They do not claim causality unless the upstream experiment evidence explicitly supports causal attribution.

## 10. Risk Model

Risk levels:

- `CRITICAL`
- `HIGH`
- `MEDIUM`
- `LOW`
- `NONE`
- `UNKNOWN`

Initial risk types:

- `PERFORMANCE_DECLINE`
- `FUNNEL_DEGRADATION`
- `COST_INEFFICIENCY`
- `DATA_QUALITY`
- `STALE_EVIDENCE`
- `LINEAGE_BREAK`
- `AUTHORITY_MISSING`
- `PROVIDER_HEALTH`
- `CONCENTRATION`
- `CONFLICTING_EVIDENCE`

Critical/High risk may lower readiness, but Phase 8-3 cannot execute mitigations.

## 11. Opportunity Model

Opportunity levels:

- `HIGH`
- `MEDIUM`
- `LOW`
- `NONE`
- `UNKNOWN`

Opportunity types:

- `PERFORMANCE_IMPROVEMENT`
- `FUNNEL_IMPROVEMENT`
- `COST_EFFICIENCY`
- `CHANNEL_REALLOCATION_REVIEW`
- `CONTENT_REVIEW`
- `PROVIDER_ALTERNATIVE_REVIEW`
- `DATA_QUALITY_IMPROVEMENT`

Opportunity output must be phrased as review/advisory language, never exact spend/publish/activation commands.

## 12. Threshold Model

Thresholds are policy-authored, versioned inputs. Phase 8-3 cannot author or mutate them.

Required threshold metadata:

- `threshold_id`
- `threshold_type`
- `scope`
- `value`
- `comparison`
- `policy_version`
- `effective_from`
- `effective_to`

Missing policy threshold → `UNKNOWN` / `INCOMPLETE`, never fallback to an invented threshold.

## 13. Readiness Model

States:

- `READY`
- `DEGRADED`
- `BLOCKED`
- `STALE`
- `UNKNOWN`
- `INCOMPLETE`

Precedence:

1. `BLOCKED`
2. `STALE`
3. `UNKNOWN`
4. `INCOMPLETE`
5. `DEGRADED`
6. `READY`

`READY` requires all of:

- valid lineage
- fresh enough evidence
- no critical blocker
- required KPI/evidence present
- authority context known
- deterministic evaluation completed
- no unresolved evidence conflict

Readiness does not grant execution or approval authority.

## 14. Recommendation Model

Recommendation states:

- `REVIEW`
- `MONITOR`
- `DEFER`
- `BLOCKED`
- `INSUFFICIENT_EVIDENCE`

Priority:

- `CRITICAL`
- `HIGH`
- `MEDIUM`
- `LOW`
- `INFO`

Confidence:

- numeric `0.0–1.0`
- plus classification:
  - `HIGH`
  - `MEDIUM`
  - `LOW`
  - `UNKNOWN`

Rules:

- confidence must be evidence-derived
- no confidence when evidence is missing/broken → `UNKNOWN`
- high priority does not imply execution authority
- recommendation text must remain advisory

## 15. Snapshot Model

Historical recommendation snapshots are append-only.

Required fields:

- `snapshot_id`
- `decision_id`
- `source_fingerprint`
- `recommendation`
- `priority`
- `confidence`
- `readiness`
- `evidence_refs`
- `lineage_refs`
- `created_at`
- `version`

Rules:

- deterministic snapshot ID/fingerprint
- same evidence + same policy → idempotent result
- same identity + different fingerprint → conflict
- no update/delete of historical snapshot
- returned objects are copy-isolated

## 16. Lineage

Every decision/recommendation must reference:

- Phase 8-2 KPI snapshot or metric evidence
- Phase 8-1 health/readiness evidence where used
- Phase 7 source evidence when inherited
- source record IDs
- source evidence IDs
- source fingerprint

Broken/mismatched lineage fails closed.

## 17. Determinism

Canonical fingerprint input:

- normalized scope
- normalized signals
- trend inputs
- relationship inputs
- risk/opportunity inputs
- policy threshold version
- source lineage fingerprint
- fixed evaluation time where required

Hash:

- SHA-256

No random IDs for deterministic derived records.

## 18. Safety

Forbidden data:

- API keys
- access tokens
- passwords
- credentials
- raw authorization headers
- customer names
- customer phone numbers
- customer emails
- exact residential addresses unless already approved aggregate-safe evidence explicitly requires it
- unnecessary CRM PII

Unsafe evidence → rejected or readiness UNKNOWN/BLOCKED, never silently sanitized then promoted.

## 19. Read Model

Read model sections:

- Executive Decision Summary
- Decisions Requiring Review
- Critical/High Risks
- Opportunities
- Evidence Quality
- Readiness Distribution
- Recommendation Queue
- Source Lineage

Read model may sort/filter but cannot mutate upstream records.

## 20. API Boundary

GET only:

- `GET /api/executive-decisions`
- `GET /api/executive-decisions/<decision_id>`
- `GET /api/executive-decisions/risks`
- `GET /api/executive-decisions/opportunities`
- `GET /api/executive-decisions/recommendations`
- `GET /api/executive-decisions/readiness`
- `GET /api/executive-decisions/lineage/<decision_id>`

Forbidden:

- POST
- PUT
- PATCH
- DELETE
- `/execute`
- `/approve`
- `/publish`
- `/activate`
- `/budget`
- `/provider-change`
- `/override`

## 21. Files

Create/restore:

- `executive_decision_contracts.py`
- `executive_decision_signals.py`
- `executive_decision_trends.py`
- `executive_decision_relationships.py`
- `executive_decision_risks.py`
- `executive_decision_opportunities.py`
- `executive_decision_thresholds.py`
- `executive_decision_readiness.py`
- `executive_decision_lineage.py`
- `executive_decision_determinism.py`
- `executive_decision_safety.py`
- `executive_recommendation.py`
- `executive_recommendation_priority.py`
- `executive_recommendation_confidence.py`
- `executive_recommendation_snapshot.py`
- `executive_decision_read_model.py`
- `executive_decision_api.py`
- `phase8_3_final_gate_contracts.py`
- `phase8_3_final_gate_store.py`
- `phase8_3_final_gate_service.py`
- `phase8_3_final_gate_api.py`
- `phase8_3_task1_test.py` ... `phase8_3_task19_test.py`
- `phase8_3_verify.py`

Do not create a new server, queue, orchestrator, approval engine, publisher engine, or execution engine.

## 22. Final Gate

Required domains:

1. Contract integrity
2. Signal integrity
3. Trend integrity
4. Relationship integrity
5. Risk integrity
6. Opportunity integrity
7. Threshold integrity
8. Readiness integrity
9. Recommendation integrity
10. Priority/confidence integrity
11. Snapshot immutability
12. Lineage integrity
13. Determinism
14. Safety / PII / secret integrity
15. API read-only integrity
16. Phase 8-2 regression
17. Phase 8-1 regression
18. Phase 7 source immutability
19. Zero new authority

Final marker:

`PHASE8_3_EXECUTIVE_DECISION_INTELLIGENCE_PASS = True`

Completion marker:

`PHASE8_3_COMPLETION_READY = True`
