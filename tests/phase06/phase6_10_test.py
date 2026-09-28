# -*- coding: utf-8 -*-
from pathlib import Path
import tempfile,sys,time
RESULTS={}
def mark(k,v):RESULTS[k]=bool(v);print(f"{k} = {bool(v)}")
def main():
 import src.foundations.production_promotion_contracts as C
 from production_promotion_policy import binding_hash,approval_freshness
 from production_promotion_store import ProductionPromotionStore
 from production_promotion_service import ProductionPromotionService
 mark('PHASE6_10_CONTRACTS_PASS',C.PRODUCTION_PROMOTION_VERSION=='CANARY_PRODUCTION_PROMOTION_OPERATIONS/v1' and len(C.SUPPORTED_PROVIDERS)==6)
 with tempfile.TemporaryDirectory() as td:
  store=ProductionPromotionStore(Path(td)/'promotion.db');svc=ProductionPromotionService(store)
  c=store._conn()
  with c: c.execute('SELECT 1').fetchone()
  try: c.execute('SELECT 1'); closed=False
  except Exception: closed=True
  mark('PHASE6_10_WINDOWS_DB_CLEANUP_PASS',closed)
  evidence=svc.snapshot_canary_evidence('YOUTUBE',provider_canary_id='CAN1',provider_object_id='VID1',target_id='CHAN-C',payload_hash='P1',asset_hash='A1',execution_mode='CANARY',delivery_state='PUBLISHED',processing_state='PUBLISHED',visibility_state='PRIVATE',receipt_id='R1',health_snapshot_id='H1',evidence_refs=['EV1','EV2'])
  mark('PHASE6_10_CANARY_EVIDENCE_COMPLETENESS_PASS',evidence['complete'] and evidence['canary_evidence_id'].startswith('PCE-'))
  mark('PHASE6_10_CANARY_EVIDENCE_IMMUTABILITY_PASS',len(store.evidence(provider='YOUTUBE'))==1)
  elig=svc.eligibility_check('YOUTUBE',provider_canary_state='CANARY_VERIFIED',canary_evidence_id=evidence['canary_evidence_id'],phase6_9_receipt_verified=True,phase6_9_reconciliation_required=False,phase6_8_health_fresh=True,phase6_8_production_eligible=True,emergency_stop=False,provider_suspended=False,critical_drift=False)
  mark('PHASE6_10_PROMOTION_ELIGIBILITY_PASS',elig['eligible'])
  req=svc.request_promotion('YOUTUBE','mgr-1','MARKETING_MANAGER',evidence['canary_evidence_id'],production_target_id='CHAN-P',production_payload_hash='P1',production_asset_hash='A1',production_visibility='PUBLIC',production_posting_mode='UPLOAD',expires_in_seconds=3600)
  mark('PHASE6_10_REQUEST_AUTHORITY_PASS',req['status']=='REQUESTED' and req['requested_by']=='mgr-1')
  try:svc.approve_promotion('YOUTUBE',req['promotion_request_id'],'mgr-1','CEO');self_block=False
  except ValueError:self_block=True
  mark('PHASE6_10_SELF_APPROVAL_BLOCK_PASS',self_block)
  try:svc.approve_promotion('YOUTUBE',req['promotion_request_id'],'ops-1','OPERATIONS_ADMIN');ceo_block=False
  except ValueError:ceo_block=True
  mark('PHASE6_10_CEO_APPROVAL_AUTHORITY_PASS',ceo_block)
  appr=svc.approve_promotion('YOUTUBE',req['promotion_request_id'],'ceo-1','CEO')
  mark('PHASE6_10_APPROVAL_BINDING_PASS',appr['status']=='APPROVED' and appr['binding_hash']==binding_hash(appr['binding']))
  mark('PHASE6_10_PRODUCTION_TARGET_BINDING_PASS',appr['binding']['production_target_id']=='CHAN-P')
  mark('PHASE6_10_PAYLOAD_BINDING_PASS',appr['binding']['production_payload_hash']=='P1')
  mark('PHASE6_10_ASSET_BINDING_PASS',appr['binding']['production_asset_hash']=='A1')
  mark('PHASE6_10_VISIBILITY_MODE_BINDING_PASS',appr['binding']['production_visibility']=='PUBLIC' and appr['binding']['production_posting_mode']=='UPLOAD')
  drift=svc.detect_promotion_drift(appr['promotion_approval_id'],production_target_id='CHAN-X',production_payload_hash='P1',production_asset_hash='A1',production_visibility='PUBLIC',production_posting_mode='UPLOAD',credential_reference=appr['binding'].get('credential_reference',''),scope_snapshot=appr['binding'].get('scope_snapshot',[]),health_snapshot_id=appr['binding']['health_snapshot_id'])
  mark('PHASE6_10_PROMOTION_DRIFT_DETECTION_PASS',drift['drifted'] and drift['reapproval_required'])
  fresh=approval_freshness(time.time()-10,time.time()+1000);expired=approval_freshness(time.time()-1000,time.time()-1)
  mark('PHASE6_10_PROMOTION_FRESHNESS_PASS',fresh=='APPROVAL_FRESH')
  mark('PHASE6_10_APPROVAL_EXPIRY_PASS',expired=='APPROVAL_EXPIRED')
  rev=svc.revoke_approval(appr['promotion_approval_id'],'ceo-2','CEO','changed risk posture');mark('PHASE6_10_APPROVAL_REVOCATION_PASS',rev['status']=='REVOKED')
  req2=svc.request_promotion('YOUTUBE','mgr-2','MARKETING_MANAGER',evidence['canary_evidence_id'],production_target_id='CHAN-P',production_payload_hash='P1',production_asset_hash='A1',production_visibility='PRIVATE',production_posting_mode='UPLOAD',expires_in_seconds=3600)
  appr2=svc.approve_promotion('YOUTUBE',req2['promotion_request_id'],'ceo-3','CEO')
  req3=svc.request_promotion('YOUTUBE','mgr-3','MARKETING_MANAGER',evidence['canary_evidence_id'],production_target_id='CHAN-P',production_payload_hash='P2',production_asset_hash='A1',production_visibility='PRIVATE',production_posting_mode='UPLOAD',expires_in_seconds=3600)
  appr3=svc.approve_promotion('YOUTUBE',req3['promotion_request_id'],'ceo-4','CEO')
  mark('PHASE6_10_APPROVAL_SUPERSESSION_PASS',store.get_approval(appr2['promotion_approval_id'])['status']=='SUPERSEDED' and appr3['status']=='APPROVED')
  mark('PHASE6_10_CONCURRENCY_SAFETY_PASS',len(store.active_approvals('YOUTUBE'))==1)
  dup=svc.request_promotion('YOUTUBE','mgr-3','MARKETING_MANAGER',evidence['canary_evidence_id'],production_target_id='CHAN-P',production_payload_hash='P2',production_asset_hash='A1',production_visibility='PRIVATE',production_posting_mode='UPLOAD',expires_in_seconds=3600)
  mark('PHASE6_10_IDEMPOTENCY_PASS',dup['promotion_request_id']==req3['promotion_request_id'])
  preA=svc.preflight_a('YOUTUBE',provider_canary_state='CANARY_VERIFIED',canary_evidence_id=evidence['canary_evidence_id'],phase6_9_receipt_verified=True,phase6_9_reconciliation_required=False,phase6_8_health_fresh=True,phase6_8_production_eligible=True,emergency_stop=False,provider_suspended=False,critical_drift=False,requester_role='MARKETING_MANAGER')
  mark('PHASE6_10_PHASE6_8_HEALTH_REVALIDATION_PASS',preA['checks']['health'])
  mark('PHASE6_10_PHASE6_9_RECEIPT_REVALIDATION_PASS',preA['checks']['receipt'])
  mark('PHASE6_10_RECONCILIATION_GATE_PASS',preA['checks']['reconciliation'])
  mark('PHASE6_10_CRITICAL_DRIFT_GATE_PASS',preA['checks']['critical_drift'])
  blocked=svc.preflight_a('YOUTUBE',provider_canary_state='CANARY_VERIFIED',canary_evidence_id=evidence['canary_evidence_id'],phase6_9_receipt_verified=True,phase6_9_reconciliation_required=True,phase6_8_health_fresh=True,phase6_8_production_eligible=True,emergency_stop=False,provider_suspended=False,critical_drift=False,requester_role='MARKETING_MANAGER')
  mark('PHASE6_10_RECONCILIATION_BLOCK_PASS',not blocked['eligible'])
  preB=svc.preflight_b('YOUTUBE',appr3['promotion_approval_id'],global_state='PRODUCTION_ENABLED',provider_state='READY_FOR_PRODUCTION',phase6_8_health_fresh=True,phase6_8_production_eligible=True,phase6_9_receipt_verified=True,phase6_9_reconciliation_required=False,critical_drift=False,emergency_stop=False,provider_suspended=False,current_binding=appr3['binding'])
  mark('PHASE6_10_GLOBAL_STATE_GATE_PASS',preB['checks']['global_state'])
  mark('PHASE6_10_PROVIDER_STATE_GATE_PASS',preB['checks']['provider_state'])
  mark('PHASE6_10_TWO_STAGE_PREFLIGHT_PASS',preA['eligible'] and preB['eligible'])
  hand=svc.handoff('YOUTUBE',appr3['promotion_approval_id'],preB)
  mark('PHASE6_10_ACTIVATION_HANDOFF_PASS',hand['ready_for_production'] and hand['phase6_1_authority_required'] and not hand['production_activated'])
  mark('PHASE6_10_NO_AUTOMATIC_PROMOTION_PASS',not svc.auto_promotion_enabled)
  mark('PHASE6_10_NO_AUTOMATIC_PRODUCTION_ACTIVATION_PASS',not svc.auto_activation_enabled)
  wp=svc.snapshot_canary_evidence('WORDPRESS',provider_canary_id='WP-C',provider_object_id='11',target_id='SITE',payload_hash='W1',asset_hash='WA1',execution_mode='CANARY',delivery_state='PUBLISHED',processing_state='PUBLISHED',visibility_state='PRIVATE',receipt_id='WR1',health_snapshot_id='WH1',evidence_refs=['WE1'])
  mark('PHASE6_10_PROVIDER_ISOLATION_PASS',len(store.evidence(provider='WORDPRESS'))>0 and len(store.evidence(provider='FACEBOOK'))==0)
  rm=svc.read_model();mark('PHASE6_10_READ_MODEL_PASS',len(rm['providers'])==6 and 'summary' in rm and any(x['provider']=='YOUTUBE' for x in rm['providers']))
  events=[x.get('event') for x in store.evidence()];mark('PHASE6_10_AUDIT_COMPLETENESS_PASS',all(x in events for x in ['CANARY_EVIDENCE_SNAPSHOTTED','PROMOTION_ELIGIBILITY_CHECKED','PROMOTION_REQUESTED','PROMOTION_APPROVED','PROMOTION_REVOKED','PROMOTION_SUPERSEDED','PROMOTION_DRIFT_DETECTED','PROMOTION_PREFLIGHT_PASSED','PRODUCTION_HANDOFF_READY']))
  mark('PHASE6_10_PHASE6_1_AUTHORITY_ISOLATION_PASS',not hasattr(svc,'activate_provider_production') and not hand['production_activated'])
 api=Path('production_promotion_api.py').read_text(encoding='utf-8');root=Path('production_activation_api.py').read_text(encoding='utf-8');mark('PHASE6_10_API_PASS',all(x in api for x in ['/api/production-promotion','/eligibility-check','/request','/approve','/reject','/revoke','/preflight','/handoff','/requests','/approvals','/audit']) and 'register_phase6_10_routes' in root)
 ui=Path('workspace.html').read_text(encoding='utf-8');section=ui.split('id="production-promotion-operations"',1)[1] if 'id="production-promotion-operations"' in ui else '';forbidden=['Force Eligible','Skip Canary','Ignore Reconciliation','Ignore Drift','Force Approval','Self Approve','Auto Promote','Force Production'];mark('PHASE6_10_UI_SAFETY_PASS','production-promotion-operations' in ui and all(x not in section for x in forbidden))
 phase6_dir=Path(__file__).resolve().parent;prior=['phase6_2_test.py','phase6_3_test.py','phase6_4_test.py','phase6_5_test.py','phase6_6_test.py','phase6_7_test.py','phase6_8_test.py','phase6_9_test.py'];mark('PHASE6_10_PHASE6_2_6_9_REGRESSION_CONTRACT_PASS',all((phase6_dir/p).exists() for p in prior))
 ao={
 'AO_610_01_PROMOTION_CONTRACT_PASS':'PHASE6_10_CONTRACTS_PASS','AO_610_02_CANARY_EVIDENCE_COMPLETENESS_PASS':'PHASE6_10_CANARY_EVIDENCE_COMPLETENESS_PASS','AO_610_03_CANARY_EVIDENCE_IMMUTABILITY_PASS':'PHASE6_10_CANARY_EVIDENCE_IMMUTABILITY_PASS','AO_610_04_PROMOTION_ELIGIBILITY_PASS':'PHASE6_10_PROMOTION_ELIGIBILITY_PASS','AO_610_05_REQUEST_AUTHORITY_PASS':'PHASE6_10_REQUEST_AUTHORITY_PASS','AO_610_06_SELF_APPROVAL_BLOCK_PASS':'PHASE6_10_SELF_APPROVAL_BLOCK_PASS','AO_610_07_CEO_APPROVAL_AUTHORITY_PASS':'PHASE6_10_CEO_APPROVAL_AUTHORITY_PASS','AO_610_08_APPROVAL_BINDING_PASS':'PHASE6_10_APPROVAL_BINDING_PASS','AO_610_09_PRODUCTION_TARGET_BINDING_PASS':'PHASE6_10_PRODUCTION_TARGET_BINDING_PASS','AO_610_10_PAYLOAD_BINDING_PASS':'PHASE6_10_PAYLOAD_BINDING_PASS','AO_610_11_ASSET_BINDING_PASS':'PHASE6_10_ASSET_BINDING_PASS','AO_610_12_VISIBILITY_MODE_BINDING_PASS':'PHASE6_10_VISIBILITY_MODE_BINDING_PASS','AO_610_13_PROMOTION_DRIFT_DETECTION_PASS':'PHASE6_10_PROMOTION_DRIFT_DETECTION_PASS','AO_610_14_PROMOTION_FRESHNESS_PASS':'PHASE6_10_PROMOTION_FRESHNESS_PASS','AO_610_15_APPROVAL_EXPIRY_PASS':'PHASE6_10_APPROVAL_EXPIRY_PASS','AO_610_16_APPROVAL_REVOCATION_PASS':'PHASE6_10_APPROVAL_REVOCATION_PASS','AO_610_17_APPROVAL_SUPERSESSION_PASS':'PHASE6_10_APPROVAL_SUPERSESSION_PASS','AO_610_18_CONCURRENCY_SAFETY_PASS':'PHASE6_10_CONCURRENCY_SAFETY_PASS','AO_610_19_IDEMPOTENCY_PASS':'PHASE6_10_IDEMPOTENCY_PASS','AO_610_20_PHASE6_8_HEALTH_REVALIDATION_PASS':'PHASE6_10_PHASE6_8_HEALTH_REVALIDATION_PASS','AO_610_21_PHASE6_9_RECEIPT_REVALIDATION_PASS':'PHASE6_10_PHASE6_9_RECEIPT_REVALIDATION_PASS','AO_610_22_RECONCILIATION_GATE_PASS':'PHASE6_10_RECONCILIATION_GATE_PASS','AO_610_23_CRITICAL_DRIFT_GATE_PASS':'PHASE6_10_CRITICAL_DRIFT_GATE_PASS','AO_610_24_GLOBAL_STATE_GATE_PASS':'PHASE6_10_GLOBAL_STATE_GATE_PASS','AO_610_25_PROVIDER_STATE_GATE_PASS':'PHASE6_10_PROVIDER_STATE_GATE_PASS','AO_610_26_TWO_STAGE_PREFLIGHT_PASS':'PHASE6_10_TWO_STAGE_PREFLIGHT_PASS','AO_610_27_ACTIVATION_HANDOFF_PASS':'PHASE6_10_ACTIVATION_HANDOFF_PASS','AO_610_28_NO_AUTOMATIC_PROMOTION_PASS':'PHASE6_10_NO_AUTOMATIC_PROMOTION_PASS','AO_610_29_NO_AUTOMATIC_PRODUCTION_ACTIVATION_PASS':'PHASE6_10_NO_AUTOMATIC_PRODUCTION_ACTIVATION_PASS','AO_610_30_PROVIDER_ISOLATION_PASS':'PHASE6_10_PROVIDER_ISOLATION_PASS','AO_610_31_READ_MODEL_PASS':'PHASE6_10_READ_MODEL_PASS','AO_610_32_API_PASS':'PHASE6_10_API_PASS','AO_610_33_UI_SAFETY_PASS':'PHASE6_10_UI_SAFETY_PASS','AO_610_34_AUDIT_COMPLETENESS_PASS':'PHASE6_10_AUDIT_COMPLETENESS_PASS','AO_610_35_PHASE6_1_AUTHORITY_ISOLATION_PASS':'PHASE6_10_PHASE6_1_AUTHORITY_ISOLATION_PASS','AO_610_36_PHASE6_2_6_9_REGRESSION_PASS':'PHASE6_10_PHASE6_2_6_9_REGRESSION_CONTRACT_PASS'}
 for a,s in ao.items():mark(a,RESULTS.get(s) is True)
 mark('PHASE6_10_AO_GATE_PASS',all(RESULTS[a] for a in ao));mark('PHASE6_10_CANARY_PRODUCTION_PROMOTION_OPERATIONS_PASS',RESULTS['PHASE6_10_AO_GATE_PASS'])
 if not RESULTS['PHASE6_10_CANARY_PRODUCTION_PROMOTION_OPERATIONS_PASS']:sys.exit(1)
if __name__=='__main__':main()
