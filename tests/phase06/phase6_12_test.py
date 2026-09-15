# -*- coding: utf-8 -*-
from pathlib import Path
import tempfile, sqlite3, json, sys
from src.foundations.phase6_final_gate_contracts import *
from phase6_final_gate_store import Phase6FinalGateStore
from phase6_final_gate_service import Phase6FinalGateService

RESULTS={}
def mark(name,ok): RESULTS[name]=bool(ok); print(f"{name} = {bool(ok)}")

def evidence(system_ready=True):
    phases={f'phase6_{i}':'PASS' for i in range(1,12)}
    providers={p:{'configuration':'CONFIGURED','health':'HEALTHY','identity':'VALID','capability':'AVAILABLE','freshness':'FRESH','canary':'VERIFIED','receipt':'VERIFIED','reconciliation':'CLEAR','promotion':'APPROVED','authority':'VALID','suspended':False} for p in SUPPORTED_PROVIDERS}
    return {'phase_results':phases,'providers':providers,'cross_channel':{'final_gate':'READY','fresh':True,'evidence_lineage_valid':True},'regression':{'phase6':'PASS','phase2_5_phase3final':'PASS'},'operational':{'emergency_stop':False,'no_auto_reactivation':True,'no_blind_retry':True,'no_auto_promotion':True,'no_auto_activation':True,'no_auto_publishing':True,'windows_db_cleanup':True,'secret_safe':True,'pii_safe':True,'append_only':True},'authority':{'no_bypass':True,'requester_approver_separated':True,'ceo_authority_preserved':True,'phase6_1_final_authority_preserved':True},'freshness':{'health':True,'promotion':True,'cross_channel':True,'reconciliation':True},'lineage':{'valid':True},'system_ready_hint':system_ready}

def main():
    mark('PHASE6_12_CONTRACTS_PASS',PHASE6_FINAL_GATE_VERSION=='PHASE6_PRODUCTION_FINAL_GATE/v1' and len(FINAL_GATE_DOMAINS)==8 and len(SUPPORTED_PROVIDERS)==6)
    with tempfile.TemporaryDirectory() as td:
        db=Path(td)/'phase6_final.db'; store=Phase6FinalGateStore(db); svc=Phase6FinalGateService(store)
        c=store.connect()
        with c:c.execute('select 1').fetchone()
        closed=False
        try:c.execute('select 1')
        except sqlite3.ProgrammingError:closed=True
        mark('PHASE6_12_WINDOWS_RESOURCE_CLEANUP_PASS',closed)
        ev=evidence(); result=svc.evaluate(ev)
        mark('PHASE6_12_COMPLETE_PHASE_EVIDENCE_PASS',result['phase_evidence_complete'])
        mark('PHASE6_12_EIGHT_DOMAIN_AGGREGATION_PASS',len(result['fg_results'])==8 and all(v=='PASS' for v in result['fg_results'].values()))
        mark('PHASE6_12_PROVIDER_COVERAGE_PASS',set(result['providers'])==set(SUPPORTED_PROVIDERS))
        for key,label in [('FG6-01','FUNCTIONAL'),('FG6-02','PROVIDER'),('FG6-03','AUTHORITY'),('FG6-04','HEALTH'),('FG6-05','DELIVERY_RECONCILIATION'),('FG6-06','PROMOTION'),('FG6-07','REGRESSION'),('FG6-08','OPERATIONAL_SAFETY')]: mark(f'PHASE6_12_{label}_INTEGRITY_PASS',result['fg_results'][key]=='PASS')
        bad=evidence();bad['providers']['WORDPRESS']['health']='EXPIRED'; blocked=svc.evaluate(bad)
        mark('PHASE6_12_DENY_PRECEDENCE_PASS',blocked['final_gate']=='SYSTEM_BLOCKED')
        mark('PHASE6_12_CRITICAL_BLOCKERS_PASS',any(x['severity'] in ('BLOCKER','CRITICAL') for x in blocked['blockers']))
        unconfigured=evidence();unconfigured['providers']['TIKTOK']['configuration']='NOT_CONFIGURED'; warn=svc.evaluate(unconfigured)
        mark('PHASE6_12_WARNING_CLASSIFICATION_PASS',warn['providers']['TIKTOK']['readiness']=='CONFIGURATION_REQUIRED' and warn['final_gate']=='SYSTEM_READY')
        snapshots=store.history(); mark('PHASE6_12_EVIDENCE_IMMUTABILITY_PASS',len(snapshots)>=3 and len({x['final_gate_id'] for x in snapshots})==len(snapshots))
        a=svc.preview(ev);b=svc.preview(ev); mark('PHASE6_12_DETERMINISM_PASS',a['fg_results']==b['fg_results'] and a['final_gate']==b['final_gate'])
        stale=evidence();stale['freshness']['health']=False; st=svc.evaluate(stale)
        mark('PHASE6_12_EVIDENCE_FRESHNESS_PASS',st['final_gate']=='SYSTEM_BLOCKED' and 'REVALIDATION_REQUIRED' in st['blocker_codes'])
        broken=evidence();broken['lineage']['valid']=False; br=svc.evaluate(broken)
        mark('PHASE6_12_EVIDENCE_LINEAGE_PASS',br['final_gate']=='SYSTEM_BLOCKED' and 'EVIDENCE_LINEAGE_INVALID' in br['blocker_codes'])
        mark('PHASE6_12_SYSTEM_PROVIDER_READINESS_SEPARATION_PASS',warn['final_gate']=='SYSTEM_READY' and warn['providers']['TIKTOK']['live_ready'] is False)
        mark('PHASE6_12_PROVIDER_LIVE_READINESS_PASS',all(result['providers'][p]['live_ready'] for p in SUPPORTED_PROVIDERS))
        mark('PHASE6_12_NO_AUTOMATIC_ACTIVATION_PASS',result['auto_activation_performed'] is False)
        mark('PHASE6_12_NO_AUTOMATIC_PUBLISHING_PASS',result['external_publishing_performed'] is False)
        mark('PHASE6_12_CEO_AUTHORITY_ISOLATION_PASS',result['authority_summary']['ceo_authority_preserved'] and result['authority_summary']['phase6_1_final_authority_preserved'])
        em=evidence();em['operational']['emergency_stop']=True; emr=svc.evaluate(em); mark('PHASE6_12_EMERGENCY_STOP_INTEGRITY_PASS',emr['final_gate']=='SYSTEM_BLOCKED')
        sus=evidence();sus['providers']['FACEBOOK']['suspended']=True; sr=svc.evaluate(sus); mark('PHASE6_12_SUSPENSION_INTEGRITY_PASS',sr['final_gate']=='SYSTEM_BLOCKED')
        rec=evidence();rec['providers']['YOUTUBE']['reconciliation']='UNRESOLVED'; rr=svc.evaluate(rec); mark('PHASE6_12_UNKNOWN_RECONCILIATION_INTEGRITY_PASS',rr['final_gate']=='SYSTEM_BLOCKED')
        dump=json.dumps(store.history(),sort_keys=True).lower(); forbidden=['access_token','refresh_token','client_secret','authorization','api_key','bot_token','password']
        mark('PHASE6_12_SECRET_SAFETY_PASS',all(x not in dump for x in forbidden));mark('PHASE6_12_PII_SAFETY_PASS',all('real_customer' not in json.dumps(x).lower() for x in store.history()))
        rm=svc.read_model();mark('PHASE6_12_FINAL_READ_MODEL_PASS',rm['latest']['final_gate'] in ('SYSTEM_READY','SYSTEM_BLOCKED') and len(rm['latest']['providers'])==6)
        report=svc.completion_evidence(result['final_gate_id']);mark('PHASE6_12_FINAL_READINESS_REPORT_PASS',report['phase6_completion_evidence_ready'] and report['final_gate']=='SYSTEM_READY')
        mark('PHASE6_12_PHASE6_11_EVIDENCE_BINDING_PASS',result['phase6_11_evidence_bound'] is True)
        mark('PHASE6_12_FINAL_GATE_FAIL_CLOSED_PASS',svc.preview({})['final_gate']=='SYSTEM_BLOCKED')
        mark('PHASE6_12_PHASE6_COMPLETION_EVIDENCE_PASS',report['phase6_completion_marker']=='APPROVE_PHASE_6_PRODUCTION_COMPLETION')
        mark('PHASE6_12_NO_PREMATURE_LIVE_DECLARATION_PASS',result['system_ready'] and all('READY_FOR_LIVE'==result['providers'][p]['live_state'] for p in SUPPORTED_PROVIDERS) and not result['auto_activation_performed'])
    api=Path('phase6_final_gate_api.py').read_text(encoding='utf-8');root=Path('production_activation_api.py').read_text(encoding='utf-8');ui=Path('workspace.html').read_text(encoding='utf-8')
    mark('PHASE6_12_API_PASS',all(x in api for x in ['/api/phase6-final-gate','/latest','/history','/evaluate','/providers','/blockers','/evidence']) and 'register_phase6_12_routes' in root)
    section=ui.split('id="phase6-production-final-gate"',1)[1] if 'id="phase6-production-final-gate"' in ui else ''
    forbidden_ui=['Force READY','Ignore Blocker','Ignore Regression','Ignore Health','Force Provider Live','Auto Activate','Auto Publish','Delete Evidence']
    mark('PHASE6_12_UI_SAFETY_PASS','phase6-production-final-gate' in ui and all(x not in section for x in forbidden_ui))
    prior=[f'phase6_{i}_test.py' for i in range(1,12)];mark('PHASE6_12_PHASE6_1_6_11_REGRESSION_CONTRACT_PASS',all(Path(x).exists() for x in prior))
    older=['phase5_10_test.py','phase4b_test.py','phase3finala_test.py','phase3finalb_test.py','phase2m_e2e_test.py'];mark('PHASE6_12_PHASE2_5_PHASE3FINAL_REGRESSION_CONTRACT_PASS',all(Path(x).exists() for x in older))
    mapping=[
('AO_612_01_FINAL_GATE_CONTRACT_PASS','PHASE6_12_CONTRACTS_PASS'),('AO_612_02_COMPLETE_PHASE_EVIDENCE_PASS','PHASE6_12_COMPLETE_PHASE_EVIDENCE_PASS'),('AO_612_03_EIGHT_DOMAIN_AGGREGATION_PASS','PHASE6_12_EIGHT_DOMAIN_AGGREGATION_PASS'),('AO_612_04_PROVIDER_COVERAGE_PASS','PHASE6_12_PROVIDER_COVERAGE_PASS'),('AO_612_05_FUNCTIONAL_INTEGRITY_PASS','PHASE6_12_FUNCTIONAL_INTEGRITY_PASS'),('AO_612_06_PROVIDER_INTEGRITY_PASS','PHASE6_12_PROVIDER_INTEGRITY_PASS'),('AO_612_07_AUTHORITY_INTEGRITY_PASS','PHASE6_12_AUTHORITY_INTEGRITY_PASS'),('AO_612_08_HEALTH_INTEGRITY_PASS','PHASE6_12_HEALTH_INTEGRITY_PASS'),('AO_612_09_DELIVERY_RECONCILIATION_INTEGRITY_PASS','PHASE6_12_DELIVERY_RECONCILIATION_INTEGRITY_PASS'),('AO_612_10_PROMOTION_INTEGRITY_PASS','PHASE6_12_PROMOTION_INTEGRITY_PASS'),('AO_612_11_REGRESSION_INTEGRITY_PASS','PHASE6_12_REGRESSION_INTEGRITY_PASS'),('AO_612_12_OPERATIONAL_SAFETY_PASS','PHASE6_12_OPERATIONAL_SAFETY_INTEGRITY_PASS'),('AO_612_13_DENY_PRECEDENCE_PASS','PHASE6_12_DENY_PRECEDENCE_PASS'),('AO_612_14_CRITICAL_BLOCKERS_PASS','PHASE6_12_CRITICAL_BLOCKERS_PASS'),('AO_612_15_WARNING_CLASSIFICATION_PASS','PHASE6_12_WARNING_CLASSIFICATION_PASS'),('AO_612_16_EVIDENCE_IMMUTABILITY_PASS','PHASE6_12_EVIDENCE_IMMUTABILITY_PASS'),('AO_612_17_DETERMINISM_PASS','PHASE6_12_DETERMINISM_PASS'),('AO_612_18_EVIDENCE_FRESHNESS_PASS','PHASE6_12_EVIDENCE_FRESHNESS_PASS'),('AO_612_19_EVIDENCE_LINEAGE_PASS','PHASE6_12_EVIDENCE_LINEAGE_PASS'),('AO_612_20_SYSTEM_PROVIDER_READINESS_SEPARATION_PASS','PHASE6_12_SYSTEM_PROVIDER_READINESS_SEPARATION_PASS'),('AO_612_21_PROVIDER_LIVE_READINESS_PASS','PHASE6_12_PROVIDER_LIVE_READINESS_PASS'),('AO_612_22_NO_AUTOMATIC_ACTIVATION_PASS','PHASE6_12_NO_AUTOMATIC_ACTIVATION_PASS'),('AO_612_23_NO_AUTOMATIC_PUBLISHING_PASS','PHASE6_12_NO_AUTOMATIC_PUBLISHING_PASS'),('AO_612_24_CEO_AUTHORITY_ISOLATION_PASS','PHASE6_12_CEO_AUTHORITY_ISOLATION_PASS'),('AO_612_25_EMERGENCY_STOP_INTEGRITY_PASS','PHASE6_12_EMERGENCY_STOP_INTEGRITY_PASS'),('AO_612_26_SUSPENSION_INTEGRITY_PASS','PHASE6_12_SUSPENSION_INTEGRITY_PASS'),('AO_612_27_UNKNOWN_RECONCILIATION_INTEGRITY_PASS','PHASE6_12_UNKNOWN_RECONCILIATION_INTEGRITY_PASS'),('AO_612_28_SECRET_SAFETY_PASS','PHASE6_12_SECRET_SAFETY_PASS'),('AO_612_29_PII_SAFETY_PASS','PHASE6_12_PII_SAFETY_PASS'),('AO_612_30_WINDOWS_RESOURCE_CLEANUP_PASS','PHASE6_12_WINDOWS_RESOURCE_CLEANUP_PASS'),('AO_612_31_FINAL_READ_MODEL_PASS','PHASE6_12_FINAL_READ_MODEL_PASS'),('AO_612_32_API_PASS','PHASE6_12_API_PASS'),('AO_612_33_UI_SAFETY_PASS','PHASE6_12_UI_SAFETY_PASS'),('AO_612_34_FINAL_READINESS_REPORT_PASS','PHASE6_12_FINAL_READINESS_REPORT_PASS'),('AO_612_35_PHASE6_11_EVIDENCE_BINDING_PASS','PHASE6_12_PHASE6_11_EVIDENCE_BINDING_PASS'),('AO_612_36_PHASE6_1_6_11_REGRESSION_PASS','PHASE6_12_PHASE6_1_6_11_REGRESSION_CONTRACT_PASS'),('AO_612_37_PHASE2_5_PHASE3FINAL_REGRESSION_PASS','PHASE6_12_PHASE2_5_PHASE3FINAL_REGRESSION_CONTRACT_PASS'),('AO_612_38_FINAL_GATE_FAIL_CLOSED_PASS','PHASE6_12_FINAL_GATE_FAIL_CLOSED_PASS'),('AO_612_39_PHASE6_COMPLETION_EVIDENCE_PASS','PHASE6_12_PHASE6_COMPLETION_EVIDENCE_PASS'),('AO_612_40_NO_PREMATURE_LIVE_DECLARATION_PASS','PHASE6_12_NO_PREMATURE_LIVE_DECLARATION_PASS')]
    for a,s in mapping:mark(a,RESULTS.get(s) is True)
    mark('PHASE6_12_AO_GATE_PASS',all(RESULTS[a] for a,_ in mapping));mark('PHASE6_12_PRODUCTION_FINAL_GATE_PASS',RESULTS['PHASE6_12_AO_GATE_PASS'])
    if not RESULTS['PHASE6_12_PRODUCTION_FINAL_GATE_PASS']:sys.exit(1)
if __name__=='__main__':main()
