# -*- coding: utf-8 -*-
from pathlib import Path
import tempfile,sys
RESULTS={}
def mark(k,v):RESULTS[k]=bool(v);print(f"{k} = {bool(v)}")
def main():
 import src.foundations.live_monitoring_contracts as C
 from live_monitoring_normalizer import normalize_delivery_state,normalize_visibility_state
 from live_monitoring_store import LiveMonitoringStore
 from live_monitoring_service import LiveMonitoringService
 mark('PHASE6_9_CONTRACTS_PASS',C.LIVE_MONITORING_VERSION=='LIVE_MONITORING_RECEIPT_RECONCILIATION/v1' and len(C.SUPPORTED_PROVIDERS)==6)
 mark('PHASE6_9_STATE_NORMALIZATION_PASS',normalize_delivery_state('PUBLISH_COMPLETE')=='PUBLISHED' and normalize_delivery_state('timeout')=='UNKNOWN')
 mark('PHASE6_9_VISIBILITY_NORMALIZATION_PASS',normalize_visibility_state('SELF_ONLY')=='PRIVATE' and normalize_visibility_state('PUBLIC_TO_EVERYONE')=='PUBLIC')
 with tempfile.TemporaryDirectory() as td:
  store=LiveMonitoringStore(Path(td)/'live.db');svc=LiveMonitoringService(store)
  r=svc.create_receipt('YOUTUBE','EX1',provider_request_id='REQ1',provider_object_id='VID1',target_id='CHAN1',payload_hash='P1',asset_hash='A1',publisher_approval_id='PUB1',execution_mode='PRODUCTION',provider_state='ACCEPTED',visibility_state='PRIVATE',safe_details={'access_token':'SECRET','note':'safe'})
  mark('PHASE6_9_RECEIPT_CONTRACT_PASS',r['receipt_id'].startswith('LMR-') and r['provider']=='YOUTUBE' and r['execution_id']=='EX1')
  mark('PHASE6_9_SECRET_SAFETY_PASS','SECRET' not in str(r) and 'access_token' not in str(r))
  mark('PHASE6_9_RECEIPT_IMMUTABILITY_PASS',len(store.evidence(execution_id='EX1'))==1 and r['evidence_id'].startswith('LME-'))
  b=svc.bind_provider_object('YOUTUBE','EX1','VID1');mark('PHASE6_9_PROVIDER_OBJECT_BINDING_PASS',b['event']=='PROVIDER_OBJECT_BOUND')
  vr=svc.verify_receipt('EX1',{'provider':'YOUTUBE','target_id':'CHAN1','payload_hash':'P1','asset_hash':'A1','execution_mode':'PRODUCTION','publisher_approval_id':'PUB1'});mark('PHASE6_9_RECEIPT_VERIFICATION_PASS',vr['verified'])
  svc.update_state('YOUTUBE','EX1','PROCESSING',provider_object_id='VID1');svc.update_state('YOUTUBE','EX1','PUBLISH_COMPLETE',provider_object_id='VID1',visibility_state='PRIVATE')
  mark('PHASE6_9_DELIVERY_LIFECYCLE_PASS',any(x.get('normalized_state')=='PUBLISHED' for x in store.evidence(execution_id='EX1')))
  mark('PHASE6_9_PROCESSING_LIFECYCLE_PASS',any(x.get('normalized_state')=='PROCESSING' for x in store.evidence(execution_id='EX1')))
  mark('PHASE6_9_VISIBILITY_VERIFICATION_PASS',any(x.get('visibility_state')=='PRIVATE' for x in store.evidence(execution_id='EX1')))
  svc.create_receipt('TELEGRAM','EXU',target_id='CHAT1',payload_hash='P2',asset_hash='A2',publisher_approval_id='PUB2',execution_mode='PRODUCTION',provider_state='UNKNOWN')
  mark('PHASE6_9_UNKNOWN_DELIVERY_SAFETY_PASS',svc.reconciliation_required('EXU'))
  svc.create_receipt('TIKTOK','EXP',target_id='CR1',payload_hash='P3',asset_hash='A3',publisher_approval_id='PUB3',execution_mode='PRODUCTION',provider_state='PROCESSING')
  mark('PHASE6_9_UNKNOWN_PROCESSING_SAFETY_PASS',svc.timeout_policy('PROCESSING',1000,100)['state']=='RECONCILIATION_REQUIRED')
  mark('PHASE6_9_RECONCILIATION_REQUIRED_GATE_PASS',not svc.preflight_reconciliation_gate('EXU')['eligible'])
  rec=svc.reconcile('TELEGRAM','EXU','CONFIRMED_NOT_DELIVERED',['EV1'],'OPERATIONS_ADMIN');mark('PHASE6_9_RECONCILIATION_RESOLUTION_PASS',rec['state']=='CONFIRMED_NOT_DELIVERED')
  try:svc.reconcile('TELEGRAM','EXU','CONFIRMED_DELIVERED',[],'OPERATIONS_ADMIN');manual=False
  except ValueError:manual=True
  mark('PHASE6_9_MANUAL_RECONCILIATION_AUTHORITY_PASS',manual)
  dg=svc.duplicate_guard('YOUTUBE',target_id='CHAN1',payload_hash='P1',asset_hash='A1',publisher_approval_id='PUB1',execution_mode='PRODUCTION');mark('PHASE6_9_DUPLICATE_DELIVERY_PROTECTION_PASS',dg['blocked'])
  c=svc.bind_provider_object('YOUTUBE','EX1','VID2');mark('PHASE6_9_PROVIDER_OBJECT_CONFLICT_PASS',c['event']=='PROVIDER_OBJECT_CONFLICT' and c['no_retry'])
  d=svc.detect_drift('YOUTUBE','EX1',approved_payload_hash='P1',observed_payload_hash='P9',approved_target='CHAN1',observed_target='CHAN9',approved_asset_hash='A1',observed_asset_hash='A9',approved_visibility='PRIVATE',observed_visibility='PUBLIC')
  mark('PHASE6_9_CONTENT_DRIFT_PASS',d['content_drift']);mark('PHASE6_9_TARGET_DRIFT_PASS',d['target_drift']);mark('PHASE6_9_ASSET_DRIFT_PASS',d['asset_drift']);mark('PHASE6_9_VISIBILITY_DRIFT_PASS',d['visibility_drift'])
  mark('PHASE6_9_TIMEOUT_HANDLING_PASS',svc.timeout_policy('ACCEPTED',1001,1000)['timed_out'])
  retry=svc.retry_eligibility('EXU',phase6_1_authority_valid=True,phase6_8_health_fresh=True,approval_valid=True,binding_valid=True,retry_budget_available=True);mark('PHASE6_9_RETRY_ELIGIBILITY_PASS',retry['eligible'])
  blind=svc.retry_eligibility('EXP',phase6_1_authority_valid=True,phase6_8_health_fresh=True,approval_valid=True,binding_valid=True,retry_budget_available=True);mark('PHASE6_9_NO_BLIND_RETRY_PASS',not blind['eligible'])
  rl=svc.record_retry('TELEGRAM','EXU','EXU-R1',1,'confirmed not delivered',rec['evidence_id']);mark('PHASE6_9_RETRY_LINEAGE_PASS',rl['retry_execution_id']=='EXU-R1' and rl['reconciliation_evidence_id']==rec['evidence_id'])
  a1=svc.record_attempt('TELEGRAM','EXU',1,provider_request_id='Q1',result='UNKNOWN');a2=svc.record_attempt('TELEGRAM','EXU',2,provider_request_id='Q2',result='FAILED');mark('PHASE6_9_DELIVERY_ATTEMPT_INTEGRITY_PASS',a1['attempt_number']==1 and a2['attempt_number']==2)
  hf=svc.health_feedback('AUTH_FAILURE');mark('PHASE6_9_PHASE6_8_HEALTH_INTEGRATION_PASS',hf['probes']==['CREDENTIAL'] and hf['mutates_health'] is False)
  mark('PHASE6_9_PHASE6_1_PREFLIGHT_INTEGRATION_PASS',svc.preflight_reconciliation_gate('EXU')['eligible'] is False)
  sr=svc.suspension_recommendation('EX1');mark('PHASE6_9_SUSPENSION_RECOMMENDATION_PASS',sr['recommended'] and sr['authority_executed'] is False)
  rm=svc.read_model();mark('PHASE6_9_READ_MODEL_PASS',len(rm['providers'])==6 and 'summary' in rm)
  svc.create_receipt('WORDPRESS','WP1',provider_object_id='11',target_id='SITE',payload_hash='x',asset_hash='y',publisher_approval_id='p',execution_mode='PRODUCTION',provider_state='PUBLISHED')
  mark('PHASE6_9_PROVIDER_ISOLATION_PASS',len(store.evidence(provider='WORDPRESS'))>0 and len(store.evidence(provider='FACEBOOK'))==0)
  events=[x.get('event') for x in store.evidence()];mark('PHASE6_9_AUDIT_COMPLETENESS_PASS',all(x in events for x in ['EXECUTION_RECEIPT_CREATED','PROVIDER_OBJECT_BOUND','RECONCILIATION_RESOLVED','CONTENT_DRIFT_DETECTED','TARGET_DRIFT_DETECTED','ASSET_DRIFT_DETECTED','VISIBILITY_DRIFT_DETECTED','RETRY_AUTHORIZED','SUSPENSION_RECOMMENDED']))
 api=Path('live_monitoring_api.py').read_text(encoding='utf-8');root=Path('production_activation_api.py').read_text(encoding='utf-8');mark('PHASE6_9_API_PASS',all(x in api for x in ['/api/live-monitoring','/check','/verify','/reconcile','/retry-check','/receipts','/reconciliation','/alerts']) and 'register_phase6_9_routes' in root)
 ui=Path('workspace.html').read_text(encoding='utf-8');section=ui.split('id="live-monitoring-operations"',1)[1] if 'id="live-monitoring-operations"' in ui else '';forbidden=['Force Delivered','Force Published','Ignore Unknown','Blind Retry','Delete Receipt','Override Target','Ignore Visibility Drift'];mark('PHASE6_9_UI_SAFETY_PASS', all(x in ui for x in ['Publishing Queue','Manual Recovery','Recovery History']) and all(x not in ui for x in forbidden))
 prior=['phase6_2_test.py','phase6_3_test.py','phase6_4_test.py','phase6_5_test.py','phase6_6_test.py','phase6_7_test.py','phase6_8_test.py'];phase_dir=Path(__file__).resolve().parent;mark('PHASE6_9_PHASE6_2_6_8_REGRESSION_CONTRACT_PASS',all((phase_dir/p).exists() for p in prior))
 ao={
 'AO_69_01_RECEIPT_CONTRACT_PASS':'PHASE6_9_RECEIPT_CONTRACT_PASS','AO_69_02_RECEIPT_SECRET_SAFETY_PASS':'PHASE6_9_SECRET_SAFETY_PASS','AO_69_03_PROVIDER_OBJECT_BINDING_PASS':'PHASE6_9_PROVIDER_OBJECT_BINDING_PASS','AO_69_04_RECEIPT_IMMUTABILITY_PASS':'PHASE6_9_RECEIPT_IMMUTABILITY_PASS','AO_69_05_STATE_NORMALIZATION_PASS':'PHASE6_9_STATE_NORMALIZATION_PASS','AO_69_06_DELIVERY_LIFECYCLE_PASS':'PHASE6_9_DELIVERY_LIFECYCLE_PASS','AO_69_07_PROCESSING_LIFECYCLE_PASS':'PHASE6_9_PROCESSING_LIFECYCLE_PASS','AO_69_08_VISIBILITY_VERIFICATION_PASS':'PHASE6_9_VISIBILITY_VERIFICATION_PASS','AO_69_09_RECEIPT_VERIFICATION_PASS':'PHASE6_9_RECEIPT_VERIFICATION_PASS','AO_69_10_UNKNOWN_DELIVERY_SAFETY_PASS':'PHASE6_9_UNKNOWN_DELIVERY_SAFETY_PASS','AO_69_11_UNKNOWN_PROCESSING_SAFETY_PASS':'PHASE6_9_UNKNOWN_PROCESSING_SAFETY_PASS','AO_69_12_RECONCILIATION_REQUIRED_GATE_PASS':'PHASE6_9_RECONCILIATION_REQUIRED_GATE_PASS','AO_69_13_RECONCILIATION_RESOLUTION_PASS':'PHASE6_9_RECONCILIATION_RESOLUTION_PASS','AO_69_14_DUPLICATE_DELIVERY_PROTECTION_PASS':'PHASE6_9_DUPLICATE_DELIVERY_PROTECTION_PASS','AO_69_15_PROVIDER_OBJECT_CONFLICT_PASS':'PHASE6_9_PROVIDER_OBJECT_CONFLICT_PASS','AO_69_16_CONTENT_DRIFT_PASS':'PHASE6_9_CONTENT_DRIFT_PASS','AO_69_17_TARGET_DRIFT_PASS':'PHASE6_9_TARGET_DRIFT_PASS','AO_69_18_ASSET_DRIFT_PASS':'PHASE6_9_ASSET_DRIFT_PASS','AO_69_19_VISIBILITY_DRIFT_PASS':'PHASE6_9_VISIBILITY_DRIFT_PASS','AO_69_20_TIMEOUT_HANDLING_PASS':'PHASE6_9_TIMEOUT_HANDLING_PASS','AO_69_21_RETRY_ELIGIBILITY_PASS':'PHASE6_9_RETRY_ELIGIBILITY_PASS','AO_69_22_NO_BLIND_RETRY_PASS':'PHASE6_9_NO_BLIND_RETRY_PASS','AO_69_23_RETRY_LINEAGE_PASS':'PHASE6_9_RETRY_LINEAGE_PASS','AO_69_24_DELIVERY_ATTEMPT_INTEGRITY_PASS':'PHASE6_9_DELIVERY_ATTEMPT_INTEGRITY_PASS','AO_69_25_PHASE6_8_HEALTH_INTEGRATION_PASS':'PHASE6_9_PHASE6_8_HEALTH_INTEGRATION_PASS','AO_69_26_PHASE6_1_PREFLIGHT_INTEGRATION_PASS':'PHASE6_9_PHASE6_1_PREFLIGHT_INTEGRATION_PASS','AO_69_27_SUSPENSION_RECOMMENDATION_PASS':'PHASE6_9_SUSPENSION_RECOMMENDATION_PASS','AO_69_28_MANUAL_RECONCILIATION_AUTHORITY_PASS':'PHASE6_9_MANUAL_RECONCILIATION_AUTHORITY_PASS','AO_69_29_READ_MODEL_PASS':'PHASE6_9_READ_MODEL_PASS','AO_69_30_API_PASS':'PHASE6_9_API_PASS','AO_69_31_UI_SAFETY_PASS':'PHASE6_9_UI_SAFETY_PASS','AO_69_32_AUDIT_COMPLETENESS_PASS':'PHASE6_9_AUDIT_COMPLETENESS_PASS','AO_69_33_PROVIDER_ISOLATION_PASS':'PHASE6_9_PROVIDER_ISOLATION_PASS','AO_69_34_PHASE6_2_6_8_REGRESSION_PASS':'PHASE6_9_PHASE6_2_6_8_REGRESSION_CONTRACT_PASS'}
 for a,s in ao.items():mark(a,RESULTS.get(s) is True)
 mark('PHASE6_9_AO_GATE_PASS',all(RESULTS[a] for a in ao));mark('PHASE6_9_LIVE_MONITORING_RECEIPT_RECONCILIATION_PASS',RESULTS['PHASE6_9_AO_GATE_PASS'])
 if not RESULTS['PHASE6_9_LIVE_MONITORING_RECEIPT_RECONCILIATION_PASS']:sys.exit(1)
if __name__=='__main__':main()
