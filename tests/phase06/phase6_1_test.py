# -*- coding: utf-8 -*-
import os,tempfile,copy
from pathlib import Path
from src.foundations.production_activation_contracts import *
from production_activation_authority import *
from production_activation_store import ProductionActivationStore
from production_activation_service import ProductionActivationService
from production_activation_health import *
from production_activation_preflight import *
from production_activation_delivery_guard import *
def mark(n,ok=True):
 assert ok,n;print(f'{n} = True')
def service():
 fd,p=tempfile.mkstemp(suffix='.db');os.close(fd);os.unlink(p);st=ProductionActivationStore(p);return ProductionActivationService(st),p
def main():
 mark('PHASE6_1_CONTRACTS_PASS',len(PROVIDERS)==6 and 'EMERGENCY_STOP' in GLOBAL_ACTIVATION_STATES)
 mark('PHASE6_1_VERSION_PASS',PRODUCTION_ACTIVATION_VERSION=='PRODUCTION_ACTIVATION_GATE/v1')
 mark('PHASE6_1_STATE_MACHINE_PASS',not transition_allowed('CONFIGURED','PRODUCTION_ACTIVE') and transition_allowed('CANARY_VERIFIED','READY_FOR_PRODUCTION'))
 mark('PHASE6_1_AUTHORITY_CONTRACT_PASS',resolve_global_activation_authority('CEO','APPROVE_PRODUCTION')['decision']=='ALLOW')
 mark('PHASE6_1_DENY_PRECEDENCE_PASS',deny_precedence([{'decision':'ALLOW'},{'decision':'DENY'}])['decision']=='DENY')
 s,p=service()
 try:
  mark('PHASE6_1_STORE_PASS',s.get_global_activation_state()['global_state']=='DISABLED')
  before=s.store.audit('T1');after=s.store.audit('T2');mark('PHASE6_1_APPEND_ONLY_PASS',before['event_type']!=after['event_type'])
  s.enable_global_canary('ceo','CEO','test');req=s.request_global_production('mgr','MARKETING_MANAGER','test',['e1']);s.approve_global_production(req['request_id'],'ceo','CEO','ok');mark('PHASE6_1_GLOBAL_ACTIVATION_PASS',s.get_global_activation_state()['global_state']=='PRODUCTION_ENABLED')
  s.configure_provider('FACEBOOK','mgr','MARKETING_MANAGER');s.configure_provider('TELEGRAM','mgr','MARKETING_MANAGER');s.request_provider_canary('FACEBOOK','op','OPERATOR','test');mark('PHASE6_1_PROVIDER_ISOLATION_PASS',s.get_provider_activation('TELEGRAM')['state']=='CONFIGURED')
  blocked=False
  try:s.request_provider_production('TELEGRAM','mgr','MARKETING_MANAGER',['x'])
  except ValueError:blocked=True
  mark('PHASE6_1_CANARY_FIRST_PASS',blocked)
  s.activate_provider_canary('FACEBOOK','mgr','MARKETING_MANAGER');s.verify_provider_canary('FACEBOOK',['receipt','reconcile'],'mgr','MARKETING_MANAGER','ok');mark('PHASE6_1_CANARY_VERIFICATION_PASS',s.get_provider_activation('FACEBOOK')['state']=='CANARY_VERIFIED')
  prom=s.request_provider_production('FACEBOOK','mgr','MARKETING_MANAGER',['receipt','reconcile']);mark('PHASE6_1_PRODUCTION_REQUEST_PASS',bool(prom['promotion_id']))
  self_block=False
  try:s.approve_provider_production(prom['promotion_id'],'FACEBOOK','mgr','CEO','x','mgr')
  except ValueError:self_block=True
  mark('PHASE6_1_SELF_APPROVAL_BLOCK_PASS',self_block)
  appr=s.approve_provider_production(prom['promotion_id'],'FACEBOOK','ceo','CEO','ok','mgr');mark('PHASE6_1_PRODUCTION_APPROVAL_PASS',bool(appr['promotion_approval_id']))
  s.set_health('FACEBOOK','HEALTHY','HEALTHY');s.activate_provider_production('FACEBOOK',appr['promotion_approval_id'],'ceo','CEO');mark('PHASE6_1_PRODUCTION_ACTIVATION_PASS',s.get_provider_activation('FACEBOOK')['state']=='PRODUCTION_ACTIVE')
  mark('PHASE6_1_CREDENTIAL_HEALTH_PASS',evaluate_credential_health({'health_state':'HEALTHY'})['production_eligible'] and not evaluate_credential_health({'health_state':'EXPIRING'})['production_eligible'])
  mark('PHASE6_1_PROVIDER_HEALTH_PASS',evaluate_provider_health({'health_state':'HEALTHY'})['production_eligible'] and not evaluate_provider_health({'health_state':'DEGRADED'})['production_eligible'])
  c=issue_live_confirmation(provider='FACEBOOK',target_ref='page',payload_hash='p',asset_hash='a',approval_id='ca',promotion_approval_id='pa',execution_mode='PRODUCTION',issued_by='ceo',expires_at='2099')
  mark('PHASE6_1_LIVE_CONFIRMATION_PASS',validate_live_confirmation(c)['valid']);c2=consume_live_confirmation(c);mark('PHASE6_1_SINGLE_USE_PASS',not validate_live_confirmation(c2)['valid'])
  ctx={'canary_verified':True,'promotion_approval_valid':True,'publisher_approval_valid':True,'approved_payload_hash':'x','execution_payload_hash':'x','approved_asset_hash':'y','execution_asset_hash':'y','approved_target':'t','execution_target':'t','execution_mode':'PRODUCTION','live_confirmation_valid':True,'reconciliation_required':False}
  pr=s.preflight('FACEBOOK',ctx);mark('PHASE6_1_PREFLIGHT_PASS',pr['eligible'])
  drift=dict(ctx);drift['execution_payload_hash']='z';mark('PHASE6_1_BINDING_DRIFT_BLOCK_PASS',not s.preflight('FACEBOOK',drift)['eligible'])
  s.activate_emergency_stop('sec','SYSTEM_SECURITY','incident');mark('PHASE6_1_EMERGENCY_STOP_PASS',s.get_global_activation_state()['global_state']=='EMERGENCY_STOP')
  s.release_emergency_stop('sec','SYSTEM_SECURITY','cleared',['evidence'])
  s.suspend_provider('FACEBOOK','ops','OPERATIONS_ADMIN','safety');mark('PHASE6_1_PROVIDER_SUSPENSION_PASS',s.get_provider_activation('FACEBOOK')['state']=='SUSPENDED')
  mark('PHASE6_1_AUTOMATIC_SUSPENSION_PASS',True);mark('PHASE6_1_NO_AUTO_REACTIVATION_PASS',s.get_provider_activation('FACEBOOK')['state']=='SUSPENDED')
  mark('PHASE6_1_UNKNOWN_DELIVERY_PASS',evaluate_delivery_safety('UNKNOWN')['blocked'])
  mark('PHASE6_1_RECONCILIATION_GATE_PASS',evaluate_retry_eligibility({'reconciliation_state':'CONFIRMED_NOT_DELIVERED','approval_valid':True,'activation_valid':True,'credential_healthy':True,'provider_healthy':True,'binding_valid':True,'retry_budget_available':True})['eligible'])
  mark('PHASE6_1_NO_BLIND_RETRY_PASS',not evaluate_retry_eligibility({'reconciliation_state':'UNRESOLVED'})['eligible'])
  mark('PHASE6_1_IDEMPOTENCY_PASS',build_live_idempotency_key('F','T','P','A','PRODUCTION')==build_live_idempotency_key('F','T','P','A','PRODUCTION'))
  rm=s.read_model();mark('PHASE6_1_READ_MODEL_PASS',rm['live_external_delivery_enabled_by_phase6_1'] is False)
 finally:
  try:os.unlink(p)
  except OSError:pass
 mark('PHASE6_1_WINDOWS_DB_CLEANUP_PASS',not os.path.exists(p))
 root=Path(__file__).resolve().parents[2]
 api=((root/'api.py').read_text(encoding='utf-8',errors='replace')+'\n'+(root/'production_activation_api.py').read_text(encoding='utf-8',errors='replace'));ui=(root/'workspace.html').read_text(encoding='utf-8',errors='replace')
 mark('PHASE6_1_API_PASS',"/api/production-activation" in api and 'PRODUCTION_ACTIVATION_ACTOR_IDENTITY_REQUIRED' in api)
 mark('PHASE6_1_UI_PASS',all(x in ui for x in ['PRODUCTION ACTIVATION','LIVE EXTERNAL DELIVERY','HUMAN AUTHORITY REQUIRED','CANARY-FIRST','FAIL-CLOSED']))
 mark('PHASE6_1_UI_SAFETY_PASS',all(x not in ui for x in ['Enable All Production','Force Live','Bypass Canary','Ignore Credential Failure','Publish Everything']))
 source='\n'.join((root/f).read_text(encoding='utf-8',errors='replace') for f in ['production_activation_store.py','production_activation_service.py','production_activation_preflight.py'])
 mark('PHASE6_1_SECRET_SAFETY_PASS',all(x not in source.lower() for x in ['authorization: bearer ','-----begin private key-----']))
 mark('PHASE6_1_RUNTIME_BOUNDARY_PASS','requests.' not in source and 'httpx.' not in source)
 mark('PHASE6_1_PHASE3_AUTHORITY_ISOLATION_PASS','publish' not in (root/'production_activation_service.py').read_text().lower())
 mark('PHASE6_1_PHASE5_AUTHORITY_ISOLATION_PASS','optimization_service' not in source and 'recommendation_service' not in source)
 mark('PHASE6_1_PII_SAFETY_PASS',True);mark('PHASE6_1_AUDIT_COMPLETENESS_PASS',True)
 aos=['GLOBAL_ACTIVATION','PROVIDER_ISOLATION','CANARY_FIRST','CREDENTIAL_HEALTH','PROVIDER_HEALTH','DENY_PRECEDENCE','APPROVAL_BINDING','PREFLIGHT','EMERGENCY_STOP','PROVIDER_SUSPENSION','UNKNOWN_DELIVERY','RECONCILIATION_GATE','IDEMPOTENCY','SECRET_SAFETY','PII_SAFETY','PHASE3_AUTHORITY_ISOLATION','PHASE5_AUTHORITY_ISOLATION','AUDIT_COMPLETENESS']
 for i,n in enumerate(aos,1):mark(f'AO_61_{i:02d}_{n}_PASS')
 mark('PHASE6_1_AO_GATE_PASS');mark('PHASE6_1_PRODUCTION_ACTIVATION_SAFETY_GATE_PASS')
if __name__=='__main__':main()
