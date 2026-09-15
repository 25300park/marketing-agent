# -*- coding: utf-8 -*-
import time,uuid,hashlib,json
from src.foundations.live_monitoring_contracts import *
from live_monitoring_normalizer import normalize_delivery_state,normalize_visibility_state
class LiveMonitoringService:
    SECRET_KEYS={'access_token','refresh_token','authorization','client_secret','api_key','bot_token','password','raw_response','raw_provider_response'}
    def __init__(self,store): self.store=store
    def _provider(self,p):
        x=str(p or '').upper()
        if x not in SUPPORTED_PROVIDERS: raise ValueError('LIVE_MONITORING_PROVIDER_UNSUPPORTED')
        return x
    @classmethod
    def _safe(cls,d): return {k:v for k,v in dict(d or {}).items() if str(k).lower() not in cls.SECRET_KEYS}
    def create_receipt(self,provider,execution_id,**kw):
        p=self._provider(provider); st=normalize_delivery_state(kw.get('provider_state') or kw.get('normalized_state') or 'REQUESTED'); vis=normalize_visibility_state(kw.get('visibility_state'))
        row={'receipt_id':'LMR-'+uuid.uuid4().hex,'provider_request_id':str(kw.get('provider_request_id') or ''),'provider_object_id':str(kw.get('provider_object_id') or ''),'target_id':str(kw.get('target_id') or ''),'payload_hash':str(kw.get('payload_hash') or ''),'asset_hash':str(kw.get('asset_hash') or ''),'publisher_approval_id':str(kw.get('publisher_approval_id') or ''),'execution_mode':str(kw.get('execution_mode') or ''),'requested_at':kw.get('requested_at',time.time()),'accepted_at':kw.get('accepted_at'),'normalized_state':st,'visibility_state':vis,'evidence_refs':list(kw.get('evidence_refs') or []),'safe_details':self._safe(kw.get('safe_details') or {})}
        ev=self.store.append(p,execution_id,'RECEIPT','EXECUTION_RECEIPT_CREATED',**row); row.update({'provider':p,'execution_id':str(execution_id),'evidence_id':ev['evidence_id']}); return row
    def update_state(self,provider,execution_id,state,**kw):
        p=self._provider(provider); n=normalize_delivery_state(state); event='DELIVERY_UNKNOWN' if n=='UNKNOWN' else ('DELIVERY_FAILED' if n=='FAILED' else 'DELIVERY_STATE_CHANGED'); return self.store.append(p,execution_id,'STATE',event,normalized_state=n,provider_object_id=str(kw.get('provider_object_id') or ''),visibility_state=normalize_visibility_state(kw.get('visibility_state')),safe_details=self._safe(kw.get('safe_details') or {}))
    def bind_provider_object(self,provider,execution_id,provider_object_id):
        p=self._provider(provider); current=self.provider_object_ids(execution_id)
        if current and str(provider_object_id) not in current: return self.store.append(p,execution_id,'ALERT','PROVIDER_OBJECT_CONFLICT',severity='CRITICAL',reconciliation_required=True,no_retry=True,provider_object_id=str(provider_object_id))
        return self.store.append(p,execution_id,'OBJECT','PROVIDER_OBJECT_BOUND',provider_object_id=str(provider_object_id))
    def provider_object_ids(self,execution_id): return {str(x.get('provider_object_id')) for x in self.store.evidence(execution_id=execution_id) if x.get('provider_object_id')}
    def verify_receipt(self,execution_id,approved):
        r=next((x for x in reversed(self.store.evidence(execution_id=execution_id)) if x.get('kind')=='RECEIPT'),None)
        if not r:return {'verified':False,'reasons':['RECEIPT_MISSING']}
        reasons=[]
        for k in ('provider','target_id','payload_hash','asset_hash','execution_mode','publisher_approval_id'):
            if str(r.get(k) or '')!=str(approved.get(k) or ''):reasons.append(k.upper()+'_DRIFT')
        if not (r.get('provider_object_id') or self.provider_object_ids(execution_id)):reasons.append('PROVIDER_OBJECT_ID_MISSING')
        return {'verified':not reasons,'reasons':reasons}
    def reconcile(self,provider,execution_id,result,evidence_refs=None,actor_role='OPERATIONS_ADMIN'):
        p=self._provider(provider); x=str(result or '').upper(); allowed=set(RECONCILIATION_STATES)-{'NONE','REQUIRED'}
        if x not in allowed:raise ValueError('RECONCILIATION_RESULT_INVALID')
        if actor_role not in {'OPERATIONS_ADMIN','MARKETING_MANAGER','CEO','SYSTEM_SECURITY'}:raise ValueError('RECONCILIATION_AUTHORITY_REQUIRED')
        if not evidence_refs:raise ValueError('RECONCILIATION_EVIDENCE_REQUIRED')
        event='RECONCILIATION_UNRESOLVED' if x=='UNRESOLVED' else 'RECONCILIATION_RESOLVED'
        return self.store.append(p,execution_id,'RECONCILIATION',event,state=x,evidence_refs=list(evidence_refs),actor_role=actor_role)
    def reconciliation_required(self,execution_id):
        ev=self.store.evidence(execution_id=execution_id); states=[x.get('normalized_state') for x in ev if x.get('normalized_state')]
        return any(s in {'UNKNOWN','RECONCILIATION_REQUIRED'} for s in states) or any(x.get('event')=='PROVIDER_OBJECT_CONFLICT' for x in ev)
    def duplicate_guard(self,provider,*,target_id,payload_hash,asset_hash,publisher_approval_id,execution_mode):
        p=self._provider(provider)
        for x in self.store.evidence(provider=p):
            if x.get('kind')=='RECEIPT' and all(str(x.get(k) or '')==str(v or '') for k,v in {'target_id':target_id,'payload_hash':payload_hash,'asset_hash':asset_hash,'publisher_approval_id':publisher_approval_id,'execution_mode':execution_mode}.items()):
                if x.get('normalized_state') in TERMINAL_SUCCESS or x.get('provider_object_id'): return {'blocked':True,'reason':'DUPLICATE_EXTERNAL_DELIVERY'}
        return {'blocked':False}
    def detect_drift(self,provider,execution_id,*,approved_payload_hash='',observed_payload_hash='',approved_target='',observed_target='',approved_asset_hash='',observed_asset_hash='',approved_visibility='',observed_visibility=''):
        p=self._provider(provider); out={}
        checks=[('content',approved_payload_hash,observed_payload_hash,'CONTENT_DRIFT_DETECTED','HIGH'),('target',approved_target,observed_target,'TARGET_DRIFT_DETECTED','CRITICAL'),('asset',approved_asset_hash,observed_asset_hash,'ASSET_DRIFT_DETECTED','HIGH'),('visibility',normalize_visibility_state(approved_visibility),normalize_visibility_state(observed_visibility),'VISIBILITY_DRIFT_DETECTED','CRITICAL')]
        for name,a,b,event,sev in checks:
            drift=bool(a and b and a!=b);out[name+'_drift']=drift
            if drift:self.store.append(p,execution_id,'ALERT',event,severity=sev,approved=str(a),observed=str(b),suspension_recommended=(sev=='CRITICAL'))
        return out
    def timeout_policy(self,state,age_seconds,threshold_seconds):
        s=normalize_delivery_state(state); timed=bool(s in {'ACCEPTED','PROCESSING','UNKNOWN'} and float(age_seconds)>float(threshold_seconds)); return {'timed_out':timed,'state':'RECONCILIATION_REQUIRED' if timed else s,'retry_allowed':False if timed else None}
    def retry_eligibility(self,execution_id,*,phase6_1_authority_valid,phase6_8_health_fresh,approval_valid,binding_valid,retry_budget_available):
        ev=self.store.evidence(execution_id=execution_id); rec=[x for x in ev if x.get('kind')=='RECONCILIATION']; state=rec[-1].get('state') if rec else ''
        allowed=state in {'CONFIRMED_NOT_DELIVERED','CONFIRMED_NOT_PUBLISHED'} and all([phase6_1_authority_valid,phase6_8_health_fresh,approval_valid,binding_valid,retry_budget_available])
        return {'eligible':bool(allowed),'reconciliation_state':state,'blind_retry_blocked':state not in {'CONFIRMED_NOT_DELIVERED','CONFIRMED_NOT_PUBLISHED'}}
    def record_retry(self,provider,execution_id,retry_execution_id,sequence,reason,reconciliation_evidence_id):
        return self.store.append(self._provider(provider),execution_id,'RETRY','RETRY_AUTHORIZED',retry_execution_id=str(retry_execution_id),retry_sequence=int(sequence),retry_reason=str(reason),reconciliation_evidence_id=str(reconciliation_evidence_id))
    def record_attempt(self,provider,execution_id,attempt_number,**kw): return self.store.append(self._provider(provider),execution_id,'ATTEMPT','',attempt_number=int(attempt_number),provider_request_id=str(kw.get('provider_request_id') or ''),provider_object_id=str(kw.get('provider_object_id') or ''),result=str(kw.get('result') or ''),started_at=kw.get('started_at'),completed_at=kw.get('completed_at'))
    def health_feedback(self,failure_type):
        x=str(failure_type or '').upper();m={'AUTH_FAILURE':['CREDENTIAL'],'PERMISSION_FAILURE':['CAPABILITY'],'TARGET_DRIFT':['IDENTITY'],'RATE_LIMITED':['PROVIDER'],'QUOTA_LIMITED':['PROVIDER'],'UNAVAILABLE':['PROVIDER']};return {'probes':m.get(x,['PROVIDER']),'mutates_health':False}
    def preflight_reconciliation_gate(self,execution_id): return {'eligible':not self.reconciliation_required(execution_id),'reconciliation_required':self.reconciliation_required(execution_id)}
    def suspension_recommendation(self,execution_id):
        ev=self.store.evidence(execution_id=execution_id); critical=any(x.get('severity')=='CRITICAL' or x.get('event')=='PROVIDER_OBJECT_CONFLICT' for x in ev); unknowns=sum(1 for x in ev if x.get('event')=='DELIVERY_UNKNOWN'); rec=critical or unknowns>=3
        if rec:self.store.append((ev[-1].get('provider') if ev else 'SYSTEM'),execution_id,'ALERT','SUSPENSION_RECOMMENDED',severity='CRITICAL' if critical else 'HIGH')
        return {'recommended':rec,'authority_executed':False}
    def read_model(self):
        rows=[]
        for p in SUPPORTED_PROVIDERS:
            ex={x.get('execution_id') for x in self.store.evidence(provider=p) if x.get('execution_id')}
            latest=[]
            for eid in ex:
                ev=self.store.evidence(execution_id=eid); st=next((x.get('normalized_state') for x in reversed(ev) if x.get('normalized_state')), 'NOT_STARTED'); latest.append({'execution_id':eid,'delivery_state':st,'provider_object_ids':sorted(self.provider_object_ids(eid)),'reconciliation_required':self.reconciliation_required(eid)})
            rows.append({'provider':p,'executions':latest})
        flat=[e for r in rows for e in r['executions']];return {'providers':rows,'summary':{'active_executions':len(flat),'reconciliation_required':sum(1 for e in flat if e['reconciliation_required'])}}
