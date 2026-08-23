# -*- coding: utf-8 -*-
import uuid
from datetime import datetime,timezone
def _now(): return datetime.now(timezone.utc).isoformat()
def issue_live_confirmation(**kw):
 required=('provider','target_ref','payload_hash','asset_hash','approval_id','promotion_approval_id','execution_mode','issued_by','expires_at')
 if any(not kw.get(k) for k in required): raise ValueError('LIVE_CONFIRMATION_BINDING_REQUIRED')
 return {**kw,'live_confirmation_id':str(uuid.uuid4()),'issued_at':_now(),'single_use':True,'consumed_at':''}
def validate_live_confirmation(c): return {'valid':bool(c and c.get('single_use') and not c.get('consumed_at'))}
def consume_live_confirmation(c):
 if not validate_live_confirmation(c)['valid']: raise ValueError('LIVE_CONFIRMATION_INVALID')
 out=dict(c); out['consumed_at']=_now(); return out
def run_production_preflight(context):
 c=context or {}; checks={
 'global':c.get('global_state')=='PRODUCTION_ENABLED','provider':c.get('provider_state')=='PRODUCTION_ACTIVE','credential':c.get('credential_health')=='HEALTHY','provider_health':c.get('provider_health')=='HEALTHY','canary':bool(c.get('canary_verified')),'promotion':bool(c.get('promotion_approval_valid')),'publisher':bool(c.get('publisher_approval_valid')),'payload':c.get('approved_payload_hash')==c.get('execution_payload_hash'),'asset':c.get('approved_asset_hash')==c.get('execution_asset_hash'),'target':c.get('approved_target')==c.get('execution_target'),'mode':c.get('execution_mode')=='PRODUCTION','live_confirmation':bool(c.get('live_confirmation_valid')),'emergency':not c.get('emergency_stop'),'suspension':not c.get('provider_suspended'),'reconciliation':not c.get('reconciliation_required')}
 ok=all(checks.values()); return {'result':'PASS' if ok else 'BLOCKED','eligible':ok,'checks':checks,'reapproval_required':not all(checks[k] for k in ('payload','asset','target','promotion','publisher'))}
