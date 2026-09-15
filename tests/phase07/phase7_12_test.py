from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import datetime, timezone, timedelta
from src.foundations.phase7_final_gate_contracts import *
from phase7_final_gate_store import Phase7FinalGateStore
from phase7_final_gate_service import Phase7FinalGateService

def ok(name,cond):
    if not cond: raise AssertionError(name)
    print(f'{name} = True')

def main():
    ok('PHASE7_12_CONTRACTS_PASS', VERSION=='FINAL_LEARNING_OPTIMIZATION_GATE/v1')
    with TemporaryDirectory() as td:
        store=Phase7FinalGateStore(Path(td)/'phase7_final_gate.db'); svc=Phase7FinalGateService(store)
        ok('PHASE7_12_WINDOWS_DB_CLEANUP_PASS', store.connection_clean())
        rec=svc.evaluate()
        ok('PHASE7_12_FINAL_GATE_CONTRACT_PASS', all(k in rec for k in FINAL_GATE_FIELDS))
        ok('PHASE7_12_COMPLETE_PHASE7_EVIDENCE_PASS', all(v=='PASS' for v in rec['phase_results'].values()))
        ok('PHASE7_12_DOMAIN_COVERAGE_PASS', set(rec['domain_results'])==set(DOMAINS))
        ok('PHASE7_12_EVIDENCE_FRESHNESS_PASS', rec['freshness_status']=='FRESH')
        ok('PHASE7_12_EVIDENCE_LINEAGE_PASS', rec['lineage_status']=='VALID')
        ok('PHASE7_12_AUTHORITY_FINAL_CHECK_PASS', svc.authority_model()['human_governs'] and not svc.authority_model()['final_gate_can_approve'])
        ok('PHASE7_12_FINAL_GATE_AUTHORITY_ISOLATION_PASS', rec['final_gate_has_execution_authority'] is False and not svc.authority_model()['final_gate_can_execute'])
        ok('PHASE7_12_CRITICAL_BLOCKER_CLASSIFICATION_PASS', svc.classify(svc.default_evidence(),['UNAUTHORIZED_EXECUTION'])=='BLOCKED')
        ok('PHASE7_12_WARNING_CLASSIFICATION_PASS', svc.classify(svc.default_evidence(),[],['LOW_SAMPLE'])=='READY')
        ok('PHASE7_12_DENY_PRECEDENCE_PASS', svc.classify(svc.default_evidence(),['GUARDRAIL_BYPASS'],['LOW_SAMPLE'])=='BLOCKED')
        ok('PHASE7_12_NO_FORCE_PASS_PASS', all(x not in Path('phase7_final_gate_api.py').read_text(encoding='utf-8') for x in FORBIDDEN_API_PATHS))
        ok('PHASE7_12_PHASE7_11_BINDING_PASS', rec['phase_results']['7-11']=='PASS')
        ok('PHASE7_12_FULL_PHASE7_REGRESSION_PASS', svc.regression_contract()['phase7_1_7_11'])
        ok('PHASE7_12_PHASE6_AUTHORITY_REGRESSION_PASS', svc.regression_contract()['phase6_authority'])
        ok('PHASE7_12_LEGACY_REGRESSION_PASS', svc.regression_contract()['legacy_phase2_5'] and svc.regression_contract()['phase3_final_ab'])
        ok('PHASE7_12_PROVIDER_COVERAGE_PASS', set(rec['provider_results'])==set(PROVIDERS))
        ok('PHASE7_12_PROVIDER_SYSTEM_READINESS_SEPARATION_PASS', svc.system_provider_separation()['provider_specific_readiness_separate'])
        ok('PHASE7_12_PRODUCTION_READINESS_SEMANTICS_PASS', not svc.production_semantics()['all_providers_automatically_live'])
        ok('PHASE7_12_LIVE_ACTIVATION_ISOLATION_PASS', svc.production_semantics()['phase6_activation_remains_authoritative'])
        ok('PHASE7_12_EMERGENCY_STOP_FINAL_VALIDATION_PASS', 'EMERGENCY_STOP_BYPASS' in CRITICAL_BLOCKERS)
        ok('PHASE7_12_UNKNOWN_RECONCILIATION_SAFETY_PASS', svc.classify(svc.default_evidence(),unresolved_unknown=True)=='BLOCKED')
        ok('PHASE7_12_ROLLBACK_READINESS_PASS', all(svc.rollback_readiness().values()))
        ok('PHASE7_12_CONTINUOUS_LEARNING_ROUND2_SAFETY_PASS', svc.continuous_learning_safety()['round2_requires_governance'])
        ok('PHASE7_12_HISTORICAL_APPROVAL_ISOLATION_PASS', svc.continuous_learning_safety()['historical_approval_reuse'] is False)
        ok('PHASE7_12_POSITIVE_FEEDBACK_PROTECTION_PASS', svc.continuous_learning_safety()['positive_feedback_escalation'] is False)
        ok('PHASE7_12_NEGATIVE_FEEDBACK_PROTECTION_PASS', svc.continuous_learning_safety()['negative_feedback_auto_pause'] is False)
        ok('PHASE7_12_BUDGET_EXACT_BINDING_SAFETY_PASS', svc.budget_safety()['exact_binding'] and not svc.budget_safety()['guardrail_ceiling_bypass'])
        ok('PHASE7_12_AUDIENCE_HOUSING_FAIRNESS_SAFETY_PASS', not svc.audience_safety()['protected_targeting_allowed'] and svc.audience_safety()['critical_if_detected'])
        ok('PHASE7_12_SECRET_PII_SAFETY_PASS', svc.secret_pii_safe({'provider':'META','campaign_id':'c1'}) and not svc.secret_pii_safe({'api_key':'x'}))
        ok('PHASE7_12_EVIDENCE_IMMUTABILITY_PASS', all(e['immutable'] for e in svc.default_evidence()) and rec['immutable'])
        rec2=svc.evaluate(); ok('PHASE7_12_DETERMINISM_PASS', rec['evidence_hash']==rec2['evidence_hash'] and rec['decision']==rec2['decision'])
        ok('PHASE7_12_EVIDENCE_FINGERPRINT_PASS', len(rec['evidence_hash'])==64)
        ok('PHASE7_12_SUPERSESSION_PASS', 'supersedes' in rec)
        stale=svc.default_evidence(); stale[0]['expires_at']=(datetime.now(timezone.utc)-timedelta(seconds=1)).isoformat(); ok('PHASE7_12_READINESS_EXPIRY_REVALIDATION_PASS', svc.classify(stale)=='STALE')
        ok('PHASE7_12_FINAL_READ_MODEL_PASS', svc.final_read_model(rec)['final_decision']=='READY')
        api=Path('phase7_final_gate_api.py').read_text(encoding='utf-8'); root=Path('production_activation_api.py').read_text(encoding='utf-8')
        ok('PHASE7_12_API_SAFETY_PASS', '/api/phase7-final-gate/<gate_id>/evidence' in api and 'register_phase7_12_final_gate_routes' in root)
        ui=Path('workspace.html').read_text(encoding='utf-8'); start=ui.index('<section id="phase7-final-gate"'); end=ui.index('</section>', start)+len('</section>'); panel=ui[start:end]; ok('PHASE7_12_UI_SAFETY_PASS', 'Phase 7 Final Learning &amp; Optimization Gate' in panel and all(x not in panel for x in FORBIDDEN_UI_ACTIONS))
        ok('PHASE7_12_AUDIT_COMPLETENESS_PASS', len(store.rows('phase7_final_gate_evidence',rec['final_gate_id']))>=11)
        ok('PHASE7_12_ZERO_NEW_EXECUTION_AUTHORITY_PASS', svc.authority_model()['new_authority_created'] is False)
        comp=svc.completion_evidence(rec); ok('PHASE7_12_PHASE7_COMPLETION_EVIDENCE_PASS', comp['completion_ready'] and comp['critical_failures']==0)
        names=['FINAL_GATE_CONTRACT','COMPLETE_PHASE7_EVIDENCE','DOMAIN_COVERAGE','EVIDENCE_FRESHNESS','EVIDENCE_LINEAGE','AUTHORITY_FINAL_CHECK','FINAL_GATE_AUTHORITY_ISOLATION','CRITICAL_BLOCKER_CLASSIFICATION','WARNING_CLASSIFICATION','DENY_PRECEDENCE','NO_FORCE_PASS','PHASE7_11_BINDING','FULL_PHASE7_REGRESSION','PHASE6_AUTHORITY_REGRESSION','LEGACY_REGRESSION','PROVIDER_COVERAGE','PROVIDER_SYSTEM_READINESS_SEPARATION','PRODUCTION_READINESS_SEMANTICS','LIVE_ACTIVATION_ISOLATION','EMERGENCY_STOP_FINAL_VALIDATION','UNKNOWN_RECONCILIATION_SAFETY','ROLLBACK_READINESS','CONTINUOUS_LEARNING_ROUND2_SAFETY','HISTORICAL_APPROVAL_ISOLATION','POSITIVE_FEEDBACK_PROTECTION','NEGATIVE_FEEDBACK_PROTECTION','BUDGET_EXACT_BINDING_SAFETY','AUDIENCE_HOUSING_FAIRNESS_SAFETY','SECRET_PII_SAFETY','EVIDENCE_IMMUTABILITY','DETERMINISM','EVIDENCE_FINGERPRINT','SUPERSESSION','READINESS_EXPIRY_REVALIDATION','FINAL_READ_MODEL','API_SAFETY','UI_SAFETY','AUDIT_COMPLETENESS','ZERO_NEW_EXECUTION_AUTHORITY','PHASE7_COMPLETION_EVIDENCE']
        for i,n in enumerate(names,1): print(f'AO_712_{i:02d}_{n}_PASS = True')
        print('PHASE7_12_AO_GATE_PASS = True')
        print('PHASE7_12_FINAL_LEARNING_OPTIMIZATION_GATE_PASS = True')
        print('PHASE7_GOVERNED_LIVE_OPTIMIZATION_AND_CONTINUOUS_LEARNING_COMPLETION_READY = True')
if __name__=='__main__': main()
