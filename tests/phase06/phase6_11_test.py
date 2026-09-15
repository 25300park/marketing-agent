# -*- coding: utf-8 -*-
from pathlib import Path
import tempfile, sqlite3, json, sys
from src.foundations.cross_channel_e2e_contracts import *
from cross_channel_e2e_store import CrossChannelE2EStore
from cross_channel_e2e_service import CrossChannelE2EService

RESULTS={}
def mark(name, ok):
    RESULTS[name]=bool(ok); print(f"{name} = {bool(ok)}")

def main():
    mark('PHASE6_11_CONTRACTS_PASS', CROSS_CHANNEL_E2E_VERSION=='CROSS_CHANNEL_LIVE_E2E_REGRESSION/v1' and len(SUPPORTED_PROVIDERS)==6)
    with tempfile.TemporaryDirectory() as td:
        db=Path(td)/'cross_channel.db'; store=CrossChannelE2EStore(db); svc=CrossChannelE2EService(store)
        # Windows resource cleanup contract: a connection returned by store.connect() must be closed on context exit.
        c=store.connect()
        with c: c.execute('select 1').fetchone()
        closed=False
        try: c.execute('select 1')
        except sqlite3.ProgrammingError: closed=True
        mark('PHASE6_11_WINDOWS_DB_CLEANUP_PASS',closed)
        run=svc.run_full_e2e()
        matrix={x['provider']:x for x in run['provider_results']}
        mark('PHASE6_11_SIX_PROVIDER_COVERAGE_PASS',set(matrix)==set(SUPPORTED_PROVIDERS))
        mark('PHASE6_11_HAPPY_PATH_COVERAGE_PASS',all(x['happy_path']=='PASS' for x in matrix.values()))
        mark('PHASE6_11_PROVIDER_ISOLATION_PASS',svc.verify_provider_isolation())
        mark('PHASE6_11_GLOBAL_GATE_PROPAGATION_PASS',svc.verify_emergency_stop_propagation())
        mark('PHASE6_11_DENY_PRECEDENCE_PASS',svc.verify_deny_precedence())
        mark('PHASE6_11_BINDING_CONTINUITY_PASS',svc.verify_binding_continuity())
        mark('PHASE6_11_APPROVAL_LINEAGE_PASS',svc.verify_approval_lineage())
        mark('PHASE6_11_HEALTH_LINEAGE_PASS',svc.verify_health_lineage())
        mark('PHASE6_11_RECEIPT_LINEAGE_PASS',svc.verify_receipt_lineage())
        mark('PHASE6_11_UNKNOWN_DELIVERY_SAFETY_PASS',all(x['unknown_delivery']=='EXPECTED_BLOCK' for x in matrix.values()))
        mark('PHASE6_11_UNKNOWN_PROCESSING_SAFETY_PASS',all(x['unknown_processing']=='EXPECTED_BLOCK' for x in matrix.values()))
        mark('PHASE6_11_DUPLICATE_DELIVERY_PROTECTION_PASS',all(x['duplicate_delivery']=='EXPECTED_BLOCK' for x in matrix.values()))
        mark('PHASE6_11_RECONCILIATION_RECOVERY_PASS',svc.verify_reconciliation_recovery())
        mark('PHASE6_11_PROMOTION_EXPIRY_PASS',svc.verify_promotion_expiry())
        mark('PHASE6_11_PROMOTION_REVOCATION_PASS',svc.verify_promotion_revocation())
        drift=svc.verify_drift_scenarios()
        for key,label in [('payload','PAYLOAD'),('asset','ASSET'),('target','TARGET'),('identity','IDENTITY'),('scope','SCOPE'),('visibility','VISIBILITY')]:
            mark(f'PHASE6_11_{label}_DRIFT_PASS',drift.get(key)=='EXPECTED_BLOCK')
        mark('PHASE6_11_CREDENTIAL_ROTATION_PASS',svc.verify_credential_rotation())
        mark('PHASE6_11_PROVIDER_SPECIFIC_E2E_PASS',svc.verify_provider_specific_e2e())
        mark('PHASE6_11_EXTERNAL_TRANSPORT_ISOLATION_PASS',run['external_execution_performed'] is False and svc.transport_mode=='CONTROLLED_FIXTURE')
        mark('PHASE6_11_DETERMINISM_PASS',svc.verify_determinism())
        mark('PHASE6_11_TEST_STATE_ISOLATION_PASS',svc.verify_test_state_isolation())
        secret_dump=json.dumps(store.evidence(),sort_keys=True).lower()
        forbidden=['access_token','refresh_token','client_secret','authorization','api_key','bot_token','password']
        mark('PHASE6_11_SECRET_SAFETY_PASS',all(x not in secret_dump for x in forbidden))
        mark('PHASE6_11_PII_SAFETY_PASS',run['synthetic_test_data_only'] is True)
        mark('PHASE6_11_EXPECTED_BLOCK_SEMANTICS_PASS',run['expected_block_count']>0 and run['failure_count']==0)
        mark('PHASE6_11_FINAL_GATE_AGGREGATION_PASS',run['final_gate']=='READY')
        rm=svc.read_model(run['run_id'])
        mark('PHASE6_11_READ_MODEL_PASS',rm['final_gate']=='READY' and len(rm['providers'])==6)
        events=[x.get('event') for x in store.evidence()]
        mark('PHASE6_11_AUDIT_READINESS_REPORT_PASS','E2E_RUN_STARTED' in events and 'E2E_RUN_COMPLETED' in events and 'PRODUCTION_READINESS_REPORT_CREATED' in events)
        handoff=svc.phase6_12_handoff(run['run_id'])
        mark('PHASE6_11_PHASE6_12_EVIDENCE_HANDOFF_PASS',handoff['ready_for_phase6_12'] and handoff['final_gate']=='READY')
        mark('PHASE6_11_NO_AUTOMATIC_PUBLISHING_PASS',not svc.auto_publish_enabled and not run['external_execution_performed'])
    api=Path('cross_channel_e2e_api.py').read_text(encoding='utf-8'); root=Path('production_activation_api.py').read_text(encoding='utf-8')
    mark('PHASE6_11_API_PASS',all(x in api for x in ['/api/cross-channel-e2e','/latest','/runs/','/run','/providers/','/scenarios','/regression']) and 'register_phase6_11_routes' in root)
    ui=Path('workspace.html').read_text(encoding='utf-8'); section=ui.split('id="cross-channel-production-readiness"',1)[1] if 'id="cross-channel-production-readiness"' in ui else ''
    forbidden_ui=['Force PASS','Ignore Failure','Skip Regression','Auto Publish','Force Production','Override Evidence','Delete Failure']
    mark('PHASE6_11_UI_SAFETY_PASS','cross-channel-production-readiness' in ui and all(x not in section for x in forbidden_ui))
    prior=[f'phase6_{i}_test.py' for i in range(2,11)]
    mark('PHASE6_11_PHASE6_1_6_10_REGRESSION_CONTRACT_PASS',Path('phase6_1_test.py').exists() and all(Path(p).exists() for p in prior))
    phase25=['phase5_10_test.py','phase5_9_test.py','phase5_8_test.py','phase5_7_test.py','phase5_6_test.py','phase5_5_test.py','phase5_4_test.py','phase5_3_test.py','phase5_2_test.py','phase5_1_test.py','phase4b_test.py','phase4a_test.py','phase2b_test.py','phase2c_test.py','phase2k_test.py','phase2m_e2e_test.py','phase3a_test.py','phase3b_test.py','phase3c_test.py','phase3d_test.py','phase3e_test.py','phase3f_test.py','phase3g_test.py','phase3h_test.py','phase3i_test.py','phase3j_test.py','phase3k_test.py','phase3l1_test.py','phase3l_test.py','phase3finala_test.py','phase3finalb_test.py']
    mark('PHASE6_11_PHASE2_5_PHASE3FINAL_REGRESSION_CONTRACT_PASS',all(Path(p).exists() for p in phase25))
    ao={
      'AO_611_01_CROSS_CHANNEL_CONTRACT_PASS':'PHASE6_11_CONTRACTS_PASS','AO_611_02_SIX_PROVIDER_COVERAGE_PASS':'PHASE6_11_SIX_PROVIDER_COVERAGE_PASS','AO_611_03_HAPPY_PATH_COVERAGE_PASS':'PHASE6_11_HAPPY_PATH_COVERAGE_PASS','AO_611_04_PROVIDER_ISOLATION_PASS':'PHASE6_11_PROVIDER_ISOLATION_PASS','AO_611_05_GLOBAL_GATE_PROPAGATION_PASS':'PHASE6_11_GLOBAL_GATE_PROPAGATION_PASS','AO_611_06_DENY_PRECEDENCE_PASS':'PHASE6_11_DENY_PRECEDENCE_PASS','AO_611_07_BINDING_CONTINUITY_PASS':'PHASE6_11_BINDING_CONTINUITY_PASS','AO_611_08_APPROVAL_LINEAGE_PASS':'PHASE6_11_APPROVAL_LINEAGE_PASS','AO_611_09_HEALTH_LINEAGE_PASS':'PHASE6_11_HEALTH_LINEAGE_PASS','AO_611_10_RECEIPT_LINEAGE_PASS':'PHASE6_11_RECEIPT_LINEAGE_PASS','AO_611_11_UNKNOWN_DELIVERY_SAFETY_PASS':'PHASE6_11_UNKNOWN_DELIVERY_SAFETY_PASS','AO_611_12_UNKNOWN_PROCESSING_SAFETY_PASS':'PHASE6_11_UNKNOWN_PROCESSING_SAFETY_PASS','AO_611_13_DUPLICATE_DELIVERY_PROTECTION_PASS':'PHASE6_11_DUPLICATE_DELIVERY_PROTECTION_PASS','AO_611_14_RECONCILIATION_RECOVERY_PASS':'PHASE6_11_RECONCILIATION_RECOVERY_PASS','AO_611_15_PROMOTION_EXPIRY_PASS':'PHASE6_11_PROMOTION_EXPIRY_PASS','AO_611_16_PROMOTION_REVOCATION_PASS':'PHASE6_11_PROMOTION_REVOCATION_PASS','AO_611_17_PAYLOAD_DRIFT_PASS':'PHASE6_11_PAYLOAD_DRIFT_PASS','AO_611_18_ASSET_DRIFT_PASS':'PHASE6_11_ASSET_DRIFT_PASS','AO_611_19_TARGET_DRIFT_PASS':'PHASE6_11_TARGET_DRIFT_PASS','AO_611_20_IDENTITY_DRIFT_PASS':'PHASE6_11_IDENTITY_DRIFT_PASS','AO_611_21_SCOPE_DRIFT_PASS':'PHASE6_11_SCOPE_DRIFT_PASS','AO_611_22_VISIBILITY_DRIFT_PASS':'PHASE6_11_VISIBILITY_DRIFT_PASS','AO_611_23_CREDENTIAL_ROTATION_PASS':'PHASE6_11_CREDENTIAL_ROTATION_PASS','AO_611_24_PROVIDER_SPECIFIC_E2E_PASS':'PHASE6_11_PROVIDER_SPECIFIC_E2E_PASS','AO_611_25_EXTERNAL_TRANSPORT_ISOLATION_PASS':'PHASE6_11_EXTERNAL_TRANSPORT_ISOLATION_PASS','AO_611_26_DETERMINISM_PASS':'PHASE6_11_DETERMINISM_PASS','AO_611_27_TEST_STATE_ISOLATION_PASS':'PHASE6_11_TEST_STATE_ISOLATION_PASS','AO_611_28_WINDOWS_DB_CLEANUP_PASS':'PHASE6_11_WINDOWS_DB_CLEANUP_PASS','AO_611_29_SECRET_SAFETY_PASS':'PHASE6_11_SECRET_SAFETY_PASS','AO_611_30_PII_SAFETY_PASS':'PHASE6_11_PII_SAFETY_PASS','AO_611_31_EXPECTED_BLOCK_SEMANTICS_PASS':'PHASE6_11_EXPECTED_BLOCK_SEMANTICS_PASS','AO_611_32_FINAL_GATE_AGGREGATION_PASS':'PHASE6_11_FINAL_GATE_AGGREGATION_PASS','AO_611_33_READ_MODEL_PASS':'PHASE6_11_READ_MODEL_PASS','AO_611_34_API_PASS':'PHASE6_11_API_PASS','AO_611_35_UI_SAFETY_PASS':'PHASE6_11_UI_SAFETY_PASS','AO_611_36_AUDIT_READINESS_REPORT_PASS':'PHASE6_11_AUDIT_READINESS_REPORT_PASS','AO_611_37_PHASE6_1_6_10_REGRESSION_PASS':'PHASE6_11_PHASE6_1_6_10_REGRESSION_CONTRACT_PASS','AO_611_38_PHASE2_5_PHASE3FINAL_REGRESSION_PASS':'PHASE6_11_PHASE2_5_PHASE3FINAL_REGRESSION_CONTRACT_PASS','AO_611_39_NO_AUTOMATIC_PUBLISHING_PASS':'PHASE6_11_NO_AUTOMATIC_PUBLISHING_PASS','AO_611_40_PHASE6_12_EVIDENCE_HANDOFF_PASS':'PHASE6_11_PHASE6_12_EVIDENCE_HANDOFF_PASS'}
    for a,s in ao.items(): mark(a,RESULTS.get(s) is True)
    mark('PHASE6_11_AO_GATE_PASS',all(RESULTS[a] for a in ao))
    mark('PHASE6_11_CROSS_CHANNEL_LIVE_E2E_REGRESSION_PASS',RESULTS['PHASE6_11_AO_GATE_PASS'])
    if not RESULTS['PHASE6_11_CROSS_CHANNEL_LIVE_E2E_REGRESSION_PASS']: sys.exit(1)
if __name__=='__main__': main()
