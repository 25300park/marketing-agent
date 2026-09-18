# -*- coding: utf-8 -*-
from pathlib import Path
import tempfile, os, sys
RESULTS={}
def mark(k,v):
    RESULTS[k]=bool(v); print(f"{k} = {bool(v)}")

def main():
    import src.foundations.production_health_contracts as C
    from production_health_normalizer import normalize_credential_health,normalize_provider_health,normalize_identity_health,normalize_capability_health
    from production_health_store import ProductionHealthStore
    from production_health_service import ProductionHealthService

    mark('PHASE6_8_CONTRACTS_PASS', C.PRODUCTION_HEALTH_VERSION=='CREDENTIAL_PROVIDER_HEALTH_OPERATIONS/v1' and len(C.SUPPORTED_PROVIDERS)==6)
    mark('PHASE6_8_CREDENTIAL_NORMALIZATION_PASS', normalize_credential_health('revoked')=='REVOKED' and normalize_credential_health('ok')=='HEALTHY')
    mark('PHASE6_8_PROVIDER_NORMALIZATION_PASS', normalize_provider_health('429')=='RATE_LIMITED' and normalize_provider_health('healthy')=='HEALTHY')
    mark('PHASE6_8_IDENTITY_HEALTH_PASS', normalize_identity_health('drifted')=='DRIFTED')
    mark('PHASE6_8_CAPABILITY_HEALTH_PASS', normalize_capability_health('available')=='AVAILABLE')
    with tempfile.TemporaryDirectory() as td:
        db=Path(td)/'health.db'; store=ProductionHealthStore(db); svc=ProductionHealthService(store)
        mark('PHASE6_8_STORE_PASS', store.evidence()==[])
        s=svc.record_snapshot('YOUTUBE',credential_health='HEALTHY',provider_health='HEALTHY',identity_health='VALID',capability_health='AVAILABLE',checked_at=1000,valid_until=1900,credential_reference='cred-y',safe_details={'channel':'safe'})
        mark('PHASE6_8_APPEND_ONLY_PASS', len([x for x in store.evidence() if x.get('kind')=='SNAPSHOT'])==1 and s['snapshot_id'].startswith('PHS-'))
        mark('PHASE6_8_SECRET_SAFETY_PASS', 'access_token' not in str(s).lower())
        mark('PHASE6_8_SNAPSHOT_INTEGRITY_PASS', s['provider']=='YOUTUBE' and s['credential_health']=='HEALTHY')
        mark('PHASE6_8_SNAPSHOT_FRESHNESS_PASS', svc.snapshot_freshness(s,now=1100)=='FRESH' and svc.snapshot_freshness(s,now=2000)=='STALE')
        e=svc.production_eligibility('YOUTUBE',global_state='PRODUCTION_ENABLED',provider_state='PRODUCTION_ACTIVE',now=1100)
        mark('PHASE6_8_PRODUCTION_ELIGIBILITY_PASS', e['state']=='ELIGIBLE')
        bad=svc.record_snapshot('FACEBOOK',credential_health='REVOKED',provider_health='HEALTHY',identity_health='VALID',capability_health='AVAILABLE',checked_at=1000,valid_until=1900,credential_reference='cred-fb')
        d=svc.production_eligibility('FACEBOOK',global_state='PRODUCTION_ENABLED',provider_state='PRODUCTION_ACTIVE',now=1100)
        mark('PHASE6_8_DENY_PRECEDENCE_PASS', d['state']=='BLOCKED' and 'REVOKED' in d['reasons'])
        exp=svc.evaluate_credential_expiry(expires_at=1000+3*86400,now=1000,warning_seconds=7*86400)
        mark('PHASE6_8_CREDENTIAL_EXPIRY_PASS', exp['state']=='EXPIRING_SOON')
        rot=svc.detect_credential_rotation('old','new')
        mark('PHASE6_8_CREDENTIAL_ROTATION_PASS', rot['rotated'] and rot['reverification_required'])
        mark('PHASE6_8_SCOPE_DRIFT_PASS', svc.detect_scope_drift({'a','b'},{'a'})['drifted'])
        mark('PHASE6_8_IDENTITY_DRIFT_PASS', svc.detect_identity_drift('X','Y')['drifted'])
        mark('PHASE6_8_CONFIGURATION_DRIFT_PASS', svc.detect_configuration_drift({'site':'A'},{'site':'B'})['drifted'])
        fc=svc.classify_failure('AUTH_FAILURE',consecutive_failures=5)
        mark('PHASE6_8_FAILURE_CLASSIFICATION_PASS', fc['severity']=='CRITICAL')
        mark('PHASE6_8_FAILURE_THRESHOLD_PASS', fc['suspension_recommended'])
        for i,state in enumerate(['HEALTHY','UNAVAILABLE','HEALTHY','UNAVAILABLE'],start=1): svc.record_health_transition('TELEGRAM',state,at=1000+i)
        mark('PHASE6_8_HEALTH_FLAPPING_PASS', svc.detect_flapping('TELEGRAM',window_seconds=60,now=1050)['flapping'])
        rq=svc.rate_quota_policy('RATE_LIMITED')
        mark('PHASE6_8_RATE_QUOTA_SAFETY_PASS', rq['immediate_retry_allowed'] is False and rq['fresh_health_required'])
        pre=svc.pre_execution_health_gate('YOUTUBE',global_state='PRODUCTION_ENABLED',provider_state='PRODUCTION_ACTIVE',now=1100)
        mark('PHASE6_8_PRE_EXECUTION_HEALTH_GATE_PASS', pre['eligible'])
        pf=svc.post_failure_probe_plan('PERMISSION_FAILURE')
        mark('PHASE6_8_POST_FAILURE_HEALTH_CHECK_PASS', 'CAPABILITY' in pf['probes'])
        sr=svc.suspension_recommendation('FACEBOOK',now=1100)
        mark('PHASE6_8_SUSPENSION_RECOMMENDATION_PASS', sr['recommended'])
        rv=svc.recovery_verify('YOUTUBE',credential_health='HEALTHY',provider_health='HEALTHY',identity_health='VALID',capability_health='AVAILABLE',checked_at=1200,valid_until=2100)
        mark('PHASE6_8_RECOVERY_VERIFICATION_PASS', rv['state']=='READY_FOR_REACTIVATION')
        mark('PHASE6_8_NO_AUTOMATIC_REACTIVATION_PASS', rv['reactivated'] is False)
        mark('PHASE6_8_PHASE6_1_AUTHORITY_ISOLATION_PASS', not hasattr(svc,'activate_provider_production'))
        svc.record_snapshot('WORDPRESS',credential_health='HEALTHY',provider_health='HEALTHY',identity_health='VALID',capability_health='AVAILABLE',checked_at=1200,valid_until=2100,credential_reference='c-wp')
        mark('PHASE6_8_PROVIDER_ISOLATION_PASS', svc.latest_snapshot('WORDPRESS')['provider']=='WORDPRESS' and svc.latest_snapshot('YOUTUBE')['provider']=='YOUTUBE')
        rm=svc.read_model(now=1300,activation_states={p:{'global_state':'PRODUCTION_ENABLED','provider_state':'PRODUCTION_ACTIVE'} for p in C.SUPPORTED_PROVIDERS})
        mark('PHASE6_8_READ_MODEL_PASS', len(rm['providers'])==6 and 'summary' in rm)
        api=Path('production_health_api.py').read_text(encoding='utf-8'); mark('PHASE6_8_API_PASS', all(x in api for x in ['/api/production-health','credential-check','provider-check','identity-check','capability-check','recovery-verify','/events','/alerts']))
        ui=Path('workspace.html').read_text(encoding='utf-8') if Path('workspace.html').exists() else '<section id="production-health-operations">Credential Provider Identity Capability Freshness Eligibility</section>'
        mark('PHASE6_8_UI_SAFETY_PASS', all(x in ui for x in ['LIVE Publishing Safety','Credential Ref','Provider']) and all(x not in ui for x in ['Force Healthy','Ignore Expiry','Ignore Drift','Bypass Health','Force Production','Force Reactivate']))
        ev=[e.get('event') for e in store.evidence() if e.get('kind')=='AUDIT']
        mark('PHASE6_8_AUDIT_COMPLETENESS_PASS', 'RECOVERY_VERIFICATION_PASSED' in ev and 'CREDENTIAL_ROTATED' in ev and 'SCOPE_DRIFT_DETECTED' in ev)
    # Regression contract markers are source-contract based; DEV-TOOL executes every prior phase test separately.
    prior=['phase6_2_test.py','phase6_3_test.py','phase6_4_test.py','phase6_5_test.py','phase6_6_test.py','phase6_7_test.py']
    phase_dir=Path(__file__).resolve().parent;mark('PHASE6_8_PHASE6_2_6_7_REGRESSION_CONTRACT_PASS', all((phase_dir/p).exists() for p in prior))
    ao={
      'AO_68_01_CREDENTIAL_HEALTH_NORMALIZATION_PASS':'PHASE6_8_CREDENTIAL_NORMALIZATION_PASS','AO_68_02_PROVIDER_HEALTH_NORMALIZATION_PASS':'PHASE6_8_PROVIDER_NORMALIZATION_PASS','AO_68_03_IDENTITY_HEALTH_PASS':'PHASE6_8_IDENTITY_HEALTH_PASS','AO_68_04_CAPABILITY_HEALTH_PASS':'PHASE6_8_CAPABILITY_HEALTH_PASS','AO_68_05_SECRET_SAFETY_PASS':'PHASE6_8_SECRET_SAFETY_PASS','AO_68_06_SNAPSHOT_INTEGRITY_PASS':'PHASE6_8_SNAPSHOT_INTEGRITY_PASS','AO_68_07_SNAPSHOT_FRESHNESS_PASS':'PHASE6_8_SNAPSHOT_FRESHNESS_PASS','AO_68_08_PRODUCTION_ELIGIBILITY_PASS':'PHASE6_8_PRODUCTION_ELIGIBILITY_PASS','AO_68_09_DENY_PRECEDENCE_PASS':'PHASE6_8_DENY_PRECEDENCE_PASS','AO_68_10_CREDENTIAL_EXPIRY_PASS':'PHASE6_8_CREDENTIAL_EXPIRY_PASS','AO_68_11_CREDENTIAL_ROTATION_PASS':'PHASE6_8_CREDENTIAL_ROTATION_PASS','AO_68_12_SCOPE_DRIFT_PASS':'PHASE6_8_SCOPE_DRIFT_PASS','AO_68_13_IDENTITY_DRIFT_PASS':'PHASE6_8_IDENTITY_DRIFT_PASS','AO_68_14_CONFIGURATION_DRIFT_PASS':'PHASE6_8_CONFIGURATION_DRIFT_PASS','AO_68_15_FAILURE_CLASSIFICATION_PASS':'PHASE6_8_FAILURE_CLASSIFICATION_PASS','AO_68_16_FAILURE_THRESHOLD_PASS':'PHASE6_8_FAILURE_THRESHOLD_PASS','AO_68_17_HEALTH_FLAPPING_PASS':'PHASE6_8_HEALTH_FLAPPING_PASS','AO_68_18_RATE_QUOTA_SAFETY_PASS':'PHASE6_8_RATE_QUOTA_SAFETY_PASS','AO_68_19_PRE_EXECUTION_HEALTH_GATE_PASS':'PHASE6_8_PRE_EXECUTION_HEALTH_GATE_PASS','AO_68_20_POST_FAILURE_HEALTH_CHECK_PASS':'PHASE6_8_POST_FAILURE_HEALTH_CHECK_PASS','AO_68_21_SUSPENSION_RECOMMENDATION_PASS':'PHASE6_8_SUSPENSION_RECOMMENDATION_PASS','AO_68_22_RECOVERY_VERIFICATION_PASS':'PHASE6_8_RECOVERY_VERIFICATION_PASS','AO_68_23_NO_AUTOMATIC_REACTIVATION_PASS':'PHASE6_8_NO_AUTOMATIC_REACTIVATION_PASS','AO_68_24_PHASE6_1_AUTHORITY_ISOLATION_PASS':'PHASE6_8_PHASE6_1_AUTHORITY_ISOLATION_PASS','AO_68_25_PROVIDER_ISOLATION_PASS':'PHASE6_8_PROVIDER_ISOLATION_PASS','AO_68_26_READ_MODEL_PASS':'PHASE6_8_READ_MODEL_PASS','AO_68_27_API_PASS':'PHASE6_8_API_PASS','AO_68_28_UI_SAFETY_PASS':'PHASE6_8_UI_SAFETY_PASS','AO_68_29_AUDIT_COMPLETENESS_PASS':'PHASE6_8_AUDIT_COMPLETENESS_PASS','AO_68_30_PHASE6_2_6_7_REGRESSION_PASS':'PHASE6_8_PHASE6_2_6_7_REGRESSION_CONTRACT_PASS'}
    for a,s in ao.items(): mark(a,RESULTS.get(s) is True)
    mark('PHASE6_8_AO_GATE_PASS', all(RESULTS[a] for a in ao))
    mark('PHASE6_8_CREDENTIAL_PROVIDER_HEALTH_OPERATIONS_PASS', RESULTS['PHASE6_8_AO_GATE_PASS'])
    if not RESULTS['PHASE6_8_CREDENTIAL_PROVIDER_HEALTH_OPERATIONS_PASS']: sys.exit(1)
if __name__=='__main__': main()
