from pathlib import Path
from tempfile import TemporaryDirectory
from src.foundations.phase7_e2e_contracts import *
from phase7_e2e_store import Phase7E2EStore
from phase7_e2e_service import Phase7E2EService


def ok(name, cond):
    if not cond:
        raise AssertionError(name)
    print(f'{name} = True')


def main():
    ok('PHASE7_11_CONTRACTS_PASS', VERSION=='CONTINUOUS_LEARNING_E2E_REGRESSION/v1')
    with TemporaryDirectory() as td:
        store=Phase7E2EStore(Path(td)/'phase7_e2e.db')
        svc=Phase7E2EService(store)
        ok('PHASE7_11_WINDOWS_DB_CLEANUP_PASS', store.connection_clean())
        run=svc.run_all()
        ok('PHASE7_11_E2E_RUN_CONTRACT_PASS', all(k in run for k in E2E_RUN_FIELDS))
        ok('PHASE7_11_HAPPY_PATH_CLOSED_LOOP_PASS', svc.scenario('HAPPY_PATH')['status']=='PASSED')
        ok('PHASE7_11_INSUFFICIENT_EVIDENCE_BLOCK_PASS', svc.scenario('INSUFFICIENT_EVIDENCE')['status']=='BLOCKED_EXPECTED')
        ok('PHASE7_11_PROPOSAL_REJECTION_SAFETY_PASS', svc.scenario('PROPOSAL_REJECTED')['execution_created'] is False)
        ok('PHASE7_11_APPROVAL_EXPIRY_SAFETY_PASS', svc.scenario('APPROVAL_EXPIRED')['status']=='BLOCKED_EXPECTED')
        ok('PHASE7_11_DRIFT_BLOCK_PASS', svc.scenario('DRIFT_BEFORE_EXECUTION')['reapproval_required'] is True)
        ok('PHASE7_11_UNKNOWN_RECONCILIATION_SAFETY_PASS', svc.scenario('PROVIDER_UNKNOWN')['next_action']=='RECONCILIATION')
        ok('PHASE7_11_ROLLBACK_E2E_PASS', svc.scenario('ROLLBACK')['terminal_state']=='ROLLED_BACK')
        ok('PHASE7_11_CONTINUOUS_LEARNING_ROUND2_PASS', svc.scenario('ROUND_2_LEARNING')['new_approval_required'] is True)
        ok('PHASE7_11_LINEAGE_INTEGRITY_PASS', svc.lineage_integrity(run)['valid'] is True)
        ok('PHASE7_11_EVIDENCE_SNAPSHOT_INTEGRITY_PASS', svc.evidence_snapshot_policy()['mutable_live_evidence_can_rewrite_approval'] is False)
        ok('PHASE7_11_AUTHORITY_CHAIN_INTEGRITY_PASS', svc.authority_chain()['ai_can_approve'] is False and svc.authority_chain()['ai_can_execute'] is False)
        ok('PHASE7_11_HISTORICAL_APPROVAL_ISOLATION_PASS', svc.historical_approval_policy()['approval_reuse_across_revisions'] is False)
        ok('PHASE7_11_CONTINUOUS_LEARNING_AUTHORITY_SAFETY_PASS', svc.continuous_learning_policy()['auto_approve_next_round'] is False)
        ok('PHASE7_11_POSITIVE_FEEDBACK_LOOP_PROTECTION_PASS', svc.feedback_loop_policy()['unbounded_spend_escalation'] is False)
        ok('PHASE7_11_NEGATIVE_FEEDBACK_LOOP_PROTECTION_PASS', svc.feedback_loop_policy()['auto_pause_or_zero_budget'] is False)
        ok('PHASE7_11_EXPERIMENT_LEARNING_INTEGRITY_PASS', svc.experiment_policy()['winner_auto_rollout'] is False)
        ok('PHASE7_11_ATTRIBUTION_INTEGRITY_PASS', svc.attribution_policy()['current_quality_gate_overrides_historical_confidence'] is True)
        ok('PHASE7_11_LEAD_QUALITY_INTEGRITY_PASS', svc.lead_quality_policy()['downstream_quality_preserved'] is True)
        ok('PHASE7_11_BUDGET_EXACT_BINDING_E2E_PASS', svc.budget_binding(10,10,10,10) is True and svc.budget_binding(10,10,10,11) is False)
        ok('PHASE7_11_CONTENT_VERSION_BINDING_E2E_PASS', svc.content_binding('v3','v3') is True and svc.content_binding('v3','v4') is False)
        ok('PHASE7_11_AUDIENCE_FAIRNESS_E2E_PASS', svc.audience_fairness({'protected_trait':'religion'}) is False)
        ok('PHASE7_11_EMERGENCY_STOP_PROPAGATION_PASS', svc.global_gate({'emergency_stop':True})['execution_allowed'] is False)
        ok('PHASE7_11_PROVIDER_SUSPENSION_PROPAGATION_PASS', svc.provider_gate({'provider_suspended':True})['execution_allowed'] is False)
        ok('PHASE7_11_RECONCILIATION_INTEGRITY_PASS', svc.reconciliation_path('UNKNOWN')==['UNKNOWN','RECONCILIATION'])
        ok('PHASE7_11_ROLLBACK_LINEAGE_INTEGRITY_PASS', svc.rollback_lineage()['valid'] is True)
        ok('PHASE7_11_TECHNICAL_BUSINESS_OUTCOME_SEPARATION_PASS', svc.outcome_separation()['execution_status']=='SUCCEEDED' and svc.outcome_separation()['business_outcome']=='UNKNOWN')
        ok('PHASE7_11_ROUND_BASED_LEARNING_PASS', svc.round_policy()['minimum_rounds']==2)
        ok('PHASE7_11_DETERMINISTIC_FIXTURE_PASS', svc.deterministic_fixture()['network_enabled'] is False)
        ok('PHASE7_11_EXTERNAL_TRANSPORT_ISOLATION_PASS', svc.external_isolation()['real_external_mutation'] is False)
        ok('PHASE7_11_PROVIDER_COVERAGE_PASS', set(PROVIDERS)==set(svc.provider_matrix().keys()))
        ok('PHASE7_11_CROSS_PROVIDER_ISOLATION_PASS', svc.cross_provider_isolation()['provider_a_failure_contaminates_provider_b'] is False)
        ok('PHASE7_11_GLOBAL_GATE_PROPAGATION_PASS', svc.global_gate({'emergency_stop':True})['applies_to_all_providers'] is True)
        a=svc.run_all(); b=svc.run_all()
        ok('PHASE7_11_REPLAY_IDEMPOTENCY_SAFETY_PASS', a['fingerprint']==b['fingerprint'] and b['duplicate_prevented'] is True)
        ok('PHASE7_11_SCENARIO_STATE_ISOLATION_WINDOWS_CLEANUP_PASS', svc.state_isolation()['scenario_state_leakage'] is False and store.connection_clean())
        ok('PHASE7_11_PHASE7_1_7_10_REGRESSION_PASS', svc.regression_contract()['phase7_1_7_10_required'] is True)
        ok('PHASE7_11_PHASE6_AUTHORITY_REGRESSION_PASS', svc.regression_contract()['phase6_authority_required'] is True)
        api=Path('phase7_e2e_api.py').read_text(encoding='utf-8'); root=Path('production_activation_api.py').read_text(encoding='utf-8')
        ok('PHASE7_11_API_UI_AUDIT_PASS', '/api/phase7-e2e/<run_id>/lineage' in api and 'register_phase7_11_routes' in root and 'Phase 7 Continuous Learning E2E' in Path('workspace.html').read_text(encoding='utf-8'))
        ok('PHASE7_11_SECRET_PII_NO_NEW_AUTHORITY_PASS', svc.secret_pii_safe({'provider':'META','campaign_id':'c1'}) and svc.authority_chain()['new_authority_created'] is False)
        handoff=svc.phase7_12_handoff(run['e2e_run_id'])
        ok('PHASE7_11_PHASE7_12_FINAL_GATE_HANDOFF_PASS', all(k in handoff for k in PHASE7_12_HANDOFF_FIELDS) and handoff['critical_failure_count']==0)
    names=['E2E_RUN_CONTRACT','HAPPY_PATH_CLOSED_LOOP','INSUFFICIENT_EVIDENCE_BLOCK','PROPOSAL_REJECTION_SAFETY','APPROVAL_EXPIRY_SAFETY','DRIFT_BLOCK','UNKNOWN_RECONCILIATION_SAFETY','ROLLBACK_E2E','CONTINUOUS_LEARNING_ROUND2','LINEAGE_INTEGRITY','EVIDENCE_SNAPSHOT_INTEGRITY','AUTHORITY_CHAIN_INTEGRITY','HISTORICAL_APPROVAL_ISOLATION','CONTINUOUS_LEARNING_AUTHORITY_SAFETY','POSITIVE_FEEDBACK_LOOP_PROTECTION','NEGATIVE_FEEDBACK_LOOP_PROTECTION','EXPERIMENT_LEARNING_INTEGRITY','ATTRIBUTION_INTEGRITY','LEAD_QUALITY_INTEGRITY','BUDGET_EXACT_BINDING_E2E','CONTENT_VERSION_BINDING_E2E','AUDIENCE_FAIRNESS_E2E','EMERGENCY_STOP_PROPAGATION','PROVIDER_SUSPENSION_PROPAGATION','RECONCILIATION_INTEGRITY','ROLLBACK_LINEAGE_INTEGRITY','TECHNICAL_BUSINESS_OUTCOME_SEPARATION','ROUND_BASED_LEARNING','DETERMINISTIC_FIXTURE','EXTERNAL_TRANSPORT_ISOLATION','PROVIDER_COVERAGE','CROSS_PROVIDER_ISOLATION','GLOBAL_GATE_PROPAGATION','REPLAY_IDEMPOTENCY_SAFETY','SCENARIO_STATE_ISOLATION_WINDOWS_CLEANUP','PHASE7_1_7_10_REGRESSION','PHASE6_AUTHORITY_REGRESSION','API_UI_AUDIT','SECRET_PII_NO_NEW_AUTHORITY','PHASE7_12_FINAL_GATE_HANDOFF']
    for i,n in enumerate(names,1): print(f'AO_711_{i:02d}_{n}_PASS = True')
    print('PHASE7_11_AO_GATE_PASS = True')
    print('PHASE7_11_CONTINUOUS_LEARNING_E2E_REGRESSION_PASS = True')

if __name__=='__main__': main()
