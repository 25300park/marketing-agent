# Phase 23-0 — Existing Console Inventory & Gap Analysis

## Execution
- Mode: READ_ONLY_INVENTORY
- Network used: False
- Production source changed: False
- UI reference: intranet-style (Design System reference)

## Candidate Files

| File | Exists | Lines | Size |
|---|---:|---:|---:|
| `workspace.html` | True | 3533 | 174293 |
| `workspace.js` | True | 130 | 7599 |
| `api.py` | True | 4577 | 151842 |
| `app.py` | False | - | None |
| `server.py` | False | - | None |
| `gemini_bridge.py` | True | 9464 | 222661 |
| `campaign_dashboard_service.py` | True | 374 | 14845 |
| `campaign_workflow_orchestrator.py` | True | 749 | 31191 |
| `campaign_approval_service.py` | True | 44 | 2676 |
| `phase22_api.py` | True | 46 | 1368 |
| `phase22_operations_read_model.py` | True | 78 | 2264 |
| `phase22_real_canary_harness.py` | True | 105 | 3206 |
| `phase22_final_gate_service.py` | True | 40 | 1403 |

## Console Signals

| Signal | Present |
|---|---:|
| workspace_exists | True |
| workspace_has_agent | True |
| workspace_has_campaign | True |
| workspace_has_approval | True |
| workspace_has_publisher | True |
| workspace_has_facebook | True |
| workspace_has_instagram | True |
| workspace_has_wordpress | True |
| workspace_has_canary | True |
| workspace_has_audit | True |
| workspace_has_kill | True |
| phase22_api_exists | True |
| phase22_read_model_exists | True |

## Related Files
- `campaign_agent_execution_service.py` (2436 bytes)
- `campaign_amendment_service.py` (6827 bytes)
- `campaign_approval_service.py` (2676 bytes)
- `campaign_automation_runtime.py` (22247 bytes)
- `campaign_brief_service.py` (10846 bytes)
- `campaign_brief_service_before_track4b_idempotency_fix.py` (10566 bytes)
- `campaign_contracts.py` (2903 bytes)
- `campaign_dashboard_service.py` (14845 bytes)
- `campaign_deadline_service.py` (4543 bytes)
- `campaign_mock_publish_service.py` (5091 bytes)
- `campaign_operations_store.py` (40561 bytes)
- `campaign_performance_comparator.py` (3324 bytes)
- `campaign_performance_contracts.py` (2025 bytes)
- `campaign_performance_service.py` (18977 bytes)
- `campaign_performance_store.py` (6984 bytes)
- `campaign_priority_service.py` (602 bytes)
- `campaign_qa_service.py` (7785 bytes)
- `campaign_queue_service.py` (8302 bytes)
- `campaign_schedule_service.py` (3626 bytes)
- `campaign_summary_service.py` (3640 bytes)
- `campaign_template_selector.py` (1436 bytes)
- `campaign_template_service.py` (4430 bytes)
- `campaign_workflow_orchestrator.py` (31191 bytes)
- `ceo_approval_service.py` (15510 bytes)
- `executive_advisory_console_aggregation.py` (814 bytes)
- `executive_advisory_console_api.py` (620 bytes)
- `executive_advisory_console_api_contracts.py` (230 bytes)
- `executive_advisory_console_benefit.py` (202 bytes)
- `executive_advisory_console_comparison.py` (216 bytes)
- `executive_advisory_console_confidence.py` (213 bytes)
- `executive_advisory_console_conflicts.py` (279 bytes)
- `executive_advisory_console_constraints.py` (155 bytes)
- `executive_advisory_console_contracts.py` (276 bytes)
- `executive_advisory_console_detail.py` (266 bytes)
- `executive_advisory_console_determinism.py` (717 bytes)
- `executive_advisory_console_evidence.py` (278 bytes)
- `executive_advisory_console_phase8_adapter.py` (686 bytes)
- `executive_advisory_console_priority.py` (216 bytes)
- `executive_advisory_console_read_model.py` (501 bytes)
- `executive_advisory_console_review_state.py` (288 bytes)
- `executive_advisory_console_risk.py` (251 bytes)
- `executive_advisory_console_safety.py` (1300 bytes)
- `executive_advisory_console_similar_cases.py` (186 bytes)
- `executive_advisory_console_summary.py` (203 bytes)
- `executive_console_action_availability.py` (731 bytes)
- `executive_console_alert.py` (299 bytes)
- `executive_console_api.py` (517 bytes)
- `executive_console_api_contracts.py` (239 bytes)
- `executive_console_contracts.py` (275 bytes)
- `executive_console_determinism.py` (662 bytes)
- `executive_console_evidence_link.py` (264 bytes)
- `executive_console_filter.py` (322 bytes)
- `executive_console_navigation.py` (681 bytes)
- `executive_console_panel.py` (239 bytes)
- `executive_console_permission_model.py` (323 bytes)
- `executive_console_phase8_adapter.py` (281 bytes)
- `executive_console_read_model.py` (590 bytes)
- `executive_console_role_model.py` (498 bytes)
- `executive_console_safety.py` (1215 bytes)
- `executive_console_session.py` (353 bytes)
- `executive_console_user_context.py` (217 bytes)
- `executive_console_view_state.py` (303 bytes)
- `executive_console_widget.py` (244 bytes)
- `executive_corrective_console_aggregation.py` (745 bytes)
- `executive_corrective_console_api.py` (598 bytes)
- `executive_corrective_console_api_contracts.py` (262 bytes)
- `executive_corrective_console_candidate.py` (264 bytes)
- `executive_corrective_console_case_view.py` (257 bytes)
- `executive_corrective_console_confidence.py` (202 bytes)
- `executive_corrective_console_constraints.py` (166 bytes)
- `executive_corrective_console_contracts.py` (298 bytes)
- `executive_corrective_console_cost_benefit.py` (259 bytes)
- `executive_corrective_console_determinism.py` (718 bytes)
- `executive_corrective_console_evidence.py` (298 bytes)
- `executive_corrective_console_phase8_adapter.py` (850 bytes)
- `executive_corrective_console_read_model.py` (614 bytes)
- `executive_corrective_console_readiness.py` (184 bytes)
- `executive_corrective_console_revisit.py` (272 bytes)
- `executive_corrective_console_risk_materialization.py` (293 bytes)
- `executive_corrective_console_root_cause.py` (260 bytes)
- `executive_corrective_console_safety.py` (1311 bytes)
- `executive_corrective_console_tradeoff.py` (270 bytes)
- `executive_corrective_console_variance.py` (272 bytes)
- `executive_corrective_decision_console_accountability.py` (415 bytes)
- `executive_corrective_decision_console_aggregation.py` (706 bytes)
- `executive_corrective_decision_console_api.py` (2246 bytes)
- `executive_corrective_decision_console_api_contracts.py` (343 bytes)
- `executive_corrective_decision_console_authority.py` (412 bytes)
- `executive_corrective_decision_console_checklist.py` (710 bytes)
- `executive_corrective_decision_console_consistency.py` (551 bytes)
- `executive_corrective_decision_console_constraints.py` (237 bytes)
- `executive_corrective_decision_console_context.py` (344 bytes)
- `executive_corrective_decision_console_contracts.py` (301 bytes)
- `executive_corrective_decision_console_determinism.py` (723 bytes)
- `executive_corrective_decision_console_evidence.py` (233 bytes)
- `executive_corrective_decision_console_expected_outcome.py` (214 bytes)
- `executive_corrective_decision_console_phase8_adapter.py` (777 bytes)
- `executive_corrective_decision_console_rationale.py` (193 bytes)
- `executive_corrective_decision_console_read_model.py` (553 bytes)
- `executive_corrective_decision_console_rejected_candidates.py` (173 bytes)

## Git Working Tree
- ` M api.py`
- ` M executive_decision_api.py`
- ` M executive_decision_contracts.py`
- ` M executive_decision_determinism.py`
- ` M executive_decision_lineage.py`
- ` M executive_decision_opportunities.py`
- ` M executive_decision_read_model.py`
- ` M executive_decision_readiness.py`
- ` M executive_decision_relationships.py`
- ` M executive_decision_risks.py`
- ` M executive_decision_safety.py`
- ` M executive_decision_signals.py`
- ` M executive_decision_thresholds.py`
- ` M executive_decision_trends.py`
- ` M executive_recommendation.py`
- ` M executive_recommendation_confidence.py`
- ` M executive_recommendation_priority.py`
- ` M executive_recommendation_snapshot.py`
- ` M phase8_3_final_gate_api.py`
- ` M phase8_3_final_gate_contracts.py`
- ` M phase8_3_final_gate_service.py`
- ` M phase8_3_final_gate_store.py`
- ` M phase8_3_task10_test.py`
- ` M phase8_3_task11_test.py`
- ` M phase8_3_task12_test.py`
- ` M phase8_3_task13_test.py`
- ` M phase8_3_task14_test.py`
- ` M phase8_3_task15_test.py`
- ` M phase8_3_task16_test.py`
- ` M phase8_3_task17_test.py`
- ` M phase8_3_task18_test.py`
- ` M phase8_3_task19_test.py`
- ` M phase8_3_task1_test.py`
- ` M phase8_3_task2_test.py`
- ` M phase8_3_task3_test.py`
- ` M phase8_3_task4_test.py`
- ` M phase8_3_task5_test.py`
- ` M phase8_3_task6_test.py`
- ` M phase8_3_task7_test.py`
- ` M phase8_3_task8_test.py`
- ` M phase8_3_task9_test.py`
- ` M phase8_3_verify.py`
- ` M workspace.html`
- `?? docs/implementation/`
- `?? executive_decision_e2e.py`
- `?? phase21_api.py`
- `?? phase21_audit_evidence.py`
- `?? phase21_budget_rate.py`
- `?? phase21_canary_policy.py`
- `?? phase21_canary_simulation.py`
- `?? phase21_channel_allowlist.py`
- `?? phase21_console_read_model.py`
- `?? phase21_final_gate_contracts.py`
- `?? phase21_final_gate_service.py`
- `?? phase21_final_gate_store.py`
- `?? phase21_human_authorization.py`
- `?? phase21_idempotency.py`
- `?? phase21_kill_switch.py`
- `?? phase21_live_mode_contracts.py`
- `?? phase21_live_readiness.py`
- `?? phase21_live_receipt.py`
- `?? phase21_provider_capability.py`
- `?? phase21_retry_policy.py`
- `?? phase21_rollback.py`
- `?? phase21_safety_regression.py`
- `?? phase21_secret_boundary.py`
- `?? phase21_task10_test.py`
- `?? phase21_task11_test.py`
- `?? phase21_task12_test.py`
- `?? phase21_task13_test.py`
- `?? phase21_task14_test.py`
- `?? phase21_task15_test.py`
- `?? phase21_task16_test.py`
- `?? phase21_task17_test.py`
- `?? phase21_task18_test.py`
- `?? phase21_task19_test.py`
- `?? phase21_task1_test.py`
- `?? phase21_task2_test.py`
- `?? phase21_task3_test.py`
- `?? phase21_task4_test.py`
- `?? phase21_task5_test.py`
- `?? phase21_task6_test.py`
- `?? phase21_task7_test.py`
- `?? phase21_task8_test.py`
- `?? phase21_task9_test.py`
- `?? phase21_verify.py`
- `?? phase22_api.py`
- `?? phase22_authorization_window.py`
- `?? phase22_contracts.py`
- `?? phase22_controlled_orchestrator.py`
- `?? phase22_credential_boundary.py`
- `?? phase22_final_gate_contracts.py`
- `?? phase22_final_gate_service.py`
- `?? phase22_final_gate_store.py`
- `?? phase22_kill_circuit.py`
- `?? phase22_meta_facebook_adapter.py`
- `?? phase22_meta_instagram_adapter.py`
- `?? phase22_operations_read_model.py`
- `?? phase22_preflight_reservation.py`
- `?? phase22_provider_base.py`
- `?? phase22_real_canary_evidence.json`
- `?? phase22_real_canary_harness.py`
- `?? phase22_receipt_audit.py`
- `?? phase22_retry_reconciliation.py`
- `?? phase22_task10_test.py`
- `?? phase22_task11_test.py`
- `?? phase22_task12_test.py`
- `?? phase22_task13_test.py`
- `?? phase22_task14_test.py`
- `?? phase22_task15_test.py`
- `?? phase22_task1_test.py`
- `?? phase22_task2_test.py`
- `?? phase22_task3_test.py`
- `?? phase22_task4_test.py`
- `?? phase22_task5_test.py`
- `?? phase22_task6_test.py`
- `?? phase22_task7_test.py`
- `?? phase22_task8_test.py`
- `?? phase22_task9_test.py`
- `?? phase22_transport_error_detail_test.py`
- `?? phase22_verify.py`
- `?? phase22_wordpress_adapter.py`
- `?? phase22_wordpress_com_adapter.py`
- `?? phase22_wordpress_com_adapter_test.py`
- `?? phase22_wordpress_oauth_global_scope_test.py`
- `?? phase8_master_runner_test.py`
- `?? project_master_phase_runner_test.py`
- `?? reports/`
- `?? tools/phase8_master_runner.py`
- `?? tools/project_master_phase_runner.py`
- `?? tools/track_runner.py`
- `?? tools/track_runner_test.py`
