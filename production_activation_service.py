# -*- coding: utf-8 -*-
import json,uuid
from datetime import datetime,timezone,timedelta
from src.foundations.production_activation_contracts import provider,transition_allowed
from production_activation_authority import resolve_global_activation_authority,resolve_provider_activation_authority
from production_activation_health import evaluate_credential_health,evaluate_provider_health
from production_activation_preflight import run_production_preflight
class ProductionActivationService:
 def __init__(self,store):self.store=store
 @staticmethod
 def _require(v,code):
  if not str(v or '').strip():raise ValueError(code)
  return str(v).strip()
 def _auth(self,d):
  if d.get('decision')!='ALLOW':raise ValueError('PRODUCTION_ACTIVATION_AUTHORITY_DENIED')
 def get_global_activation_state(self):return self.store.global_state()
 def enable_global_canary(self,actor_id,actor_role,reason):
  self._require(actor_id,'ACTOR_ID_REQUIRED');self._require(reason,'REASON_REQUIRED');self._auth(resolve_global_activation_authority(actor_role,'ENABLE_CANARY'));self.store.audit('GLOBAL_CANARY_ENABLED',payload={'actor_id':actor_id});return self.store.set_global('CANARY_ONLY')
 def request_global_production(self,actor_id,actor_role,reason,evidence_refs):
  self._auth(resolve_global_activation_authority(actor_role,'REQUEST_PRODUCTION')); rid=str(uuid.uuid4()); return self.store.append('production_activation_requests',{'request_id':rid,'request_type':'GLOBAL_PRODUCTION','requested_by':self._require(actor_id,'ACTOR_ID_REQUIRED'),'requester_role':actor_role,'evidence_json':json.dumps(evidence_refs or []),'provider':''},'request_id')
 def approve_global_production(self,request_id,actor_id,actor_role,reason):
  self._auth(resolve_global_activation_authority(actor_role,'APPROVE_PRODUCTION')); self._require(actor_id,'ACTOR_ID_REQUIRED');self._require(reason,'REASON_REQUIRED');self.store.append('production_activation_approvals',{'request_id':request_id,'provider':'','approved_by':actor_id,'approver_role':actor_role,'decision':'APPROVED','reason':reason,'expires_at':(datetime.now(timezone.utc)+timedelta(hours=24)).isoformat()},'approval_id');self.store.audit('GLOBAL_PRODUCTION_APPROVED',payload={'request_id':request_id});return self.store.set_global('PRODUCTION_ENABLED')
 def configure_provider(self,p,actor_id,actor_role):
  p=provider(p);self._require(actor_id,'ACTOR_ID_REQUIRED');return self.store.upsert_provider(p,state='CONFIGURED')
 def get_provider_activation(self,p):return self.store.provider_state(provider(p)) or {'provider':provider(p),'state':'NOT_CONFIGURED','credential_health':'UNKNOWN','provider_health':'UNKNOWN'}
 def request_provider_canary(self,p,actor_id,actor_role,reason):
  p=provider(p);self._auth(resolve_provider_activation_authority(actor_role,'REQUEST_CANARY'));s=self.get_provider_activation(p)['state'];
  if s not in {'CONFIGURED','HEALTH_CHECK_REQUIRED'}:raise ValueError('CANARY_REQUEST_STATE_INVALID')
  self.store.audit('PROVIDER_CANARY_REQUESTED',p,{'actor_id':actor_id,'reason':reason});return self.store.upsert_provider(p,state='READY_FOR_CANARY')
 def activate_provider_canary(self,p,actor_id,actor_role):
  p=provider(p);self._auth(resolve_provider_activation_authority(actor_role,'ACTIVATE_CANARY'));
  if self.get_provider_activation(p)['state']!='READY_FOR_CANARY':raise ValueError('CANARY_ACTIVATION_STATE_INVALID')
  self.store.audit('PROVIDER_CANARY_ACTIVATED',p,{'actor_id':actor_id});return self.store.upsert_provider(p,state='CANARY_ACTIVE')
 def verify_provider_canary(self,p,evidence_refs,actor_id,actor_role,reason):
  p=provider(p);self._auth(resolve_provider_activation_authority(actor_role,'VERIFY_CANARY'));
  if self.get_provider_activation(p)['state']!='CANARY_ACTIVE' or len(evidence_refs or [])<2:raise ValueError('CANARY_VERIFICATION_EVIDENCE_REQUIRED')
  self.store.audit('PROVIDER_CANARY_VERIFIED',p,{'evidence_refs':evidence_refs});return self.store.upsert_provider(p,state='CANARY_VERIFIED')
 def request_provider_production(self,p,requested_by,requester_role,canary_evidence_refs):
  p=provider(p);self._auth(resolve_provider_activation_authority(requester_role,'REQUEST_PRODUCTION'));
  if self.get_provider_activation(p)['state']!='CANARY_VERIFIED':raise ValueError('CANARY_VERIFICATION_REQUIRED')
  row=self.store.append('provider_promotion_requests',{'provider':p,'requested_by':requested_by,'requester_role':requester_role,'canary_evidence_json':json.dumps(canary_evidence_refs or [])},'promotion_id');self.store.upsert_provider(p,state='READY_FOR_PRODUCTION');self.store.audit('PROVIDER_PRODUCTION_REQUESTED',p,{'promotion_id':row['promotion_id']});return row
 def approve_provider_production(self,promotion_id,p,approved_by,approver_role,reason,requester_id):
  p=provider(p);self._auth(resolve_provider_activation_authority(approver_role,'APPROVE_PRODUCTION'));
  if approved_by==requester_id:raise ValueError('PRODUCTION_SELF_APPROVAL_BLOCKED')
  row=self.store.append('provider_promotion_approvals',{'promotion_id':promotion_id,'provider':p,'approved_by':approved_by,'approver_role':approver_role,'reason':reason,'expires_at':(datetime.now(timezone.utc)+timedelta(hours=24)).isoformat()},'promotion_approval_id');self.store.upsert_provider(p,promotion_id=row['promotion_approval_id']);self.store.audit('PROVIDER_PRODUCTION_APPROVED',p,{'promotion_approval_id':row['promotion_approval_id']});return row
 def set_health(self,p,credential_health=None,provider_health=None):return self.store.upsert_provider(provider(p),credential_health=credential_health,provider_health=provider_health)
 def activate_provider_production(self,p,promotion_approval_id,actor_id,actor_role):
  p=provider(p);self._auth(resolve_provider_activation_authority(actor_role,'ACTIVATE_PRODUCTION'));s=self.get_provider_activation(p)
  if self.store.global_state()['global_state']!='PRODUCTION_ENABLED' or s['state']!='READY_FOR_PRODUCTION' or s['credential_health']!='HEALTHY' or s['provider_health']!='HEALTHY' or s['current_promotion_approval_id']!=promotion_approval_id:raise ValueError('PRODUCTION_ACTIVATION_PRECONDITION_FAILED')
  self.store.audit('PROVIDER_PRODUCTION_ACTIVATED',p,{'actor_id':actor_id});return self.store.upsert_provider(p,state='PRODUCTION_ACTIVE')
 def suspend_provider(self,p,actor_id,actor_role,reason):
  p=provider(p);self._auth(resolve_provider_activation_authority(actor_role,'SUSPEND'));self.store.audit('PROVIDER_SUSPENDED',p,{'actor_id':actor_id,'reason':reason});return self.store.upsert_provider(p,state='SUSPENDED')
 def revoke_provider(self,p,actor_id,actor_role,reason):
  p=provider(p);self._auth(resolve_provider_activation_authority(actor_role,'REVOKE'));self.store.audit('PROVIDER_REVOKED',p,{'actor_id':actor_id,'reason':reason});return self.store.upsert_provider(p,state='REVOKED')
 def activate_emergency_stop(self,actor_id,actor_role,reason):
  self._auth(resolve_global_activation_authority(actor_role,'EMERGENCY_STOP'));self.store.audit('EMERGENCY_STOP_ACTIVATED',payload={'actor_id':actor_id,'reason':reason});return self.store.set_global('EMERGENCY_STOP',reason)
 def release_emergency_stop(self,actor_id,actor_role,reason,evidence_refs):
  self._auth(resolve_global_activation_authority(actor_role,'RELEASE_EMERGENCY_STOP'));
  if not evidence_refs:raise ValueError('EMERGENCY_RELEASE_EVIDENCE_REQUIRED')
  self.store.audit('EMERGENCY_STOP_RELEASED',payload={'actor_id':actor_id,'reason':reason,'evidence_refs':evidence_refs});return self.store.set_global('DISABLED')
 def preflight(self,p,context):
  p=provider(p);s=self.get_provider_activation(p);c=dict(context or {});c.update({'global_state':self.store.global_state()['global_state'],'provider_state':s['state'],'credential_health':s['credential_health'],'provider_health':s['provider_health'],'provider_suspended':s['state']=='SUSPENDED','emergency_stop':self.store.global_state()['global_state']=='EMERGENCY_STOP'});r=run_production_preflight(c);self.store.append('production_preflight_results',{'provider':p,'result':r['result'],'payload_json':json.dumps(r)},'preflight_id');self.store.upsert_provider(p,last_preflight=r['result']);self.store.audit('PREFLIGHT_PASSED' if r['eligible'] else 'PREFLIGHT_BLOCKED',p,r);return r
 def read_model(self):
  ps=self.store.list_providers();return {'version':'PRODUCTION_ACTIVATION_GATE/v1','global':self.store.global_state(),'providers':ps,'live_provider_count':sum(x['state']=='PRODUCTION_ACTIVE' for x in ps),'canary_provider_count':sum(x['state'] in {'CANARY_ACTIVE','CANARY_VERIFIED'} for x in ps),'suspended_provider_count':sum(x['state']=='SUSPENDED' for x in ps),'credential_warnings':sum(x['credential_health']!='HEALTHY' for x in ps),'provider_health_warnings':sum(x['provider_health']!='HEALTHY' for x in ps),'live_external_delivery_enabled_by_phase6_1':False}
