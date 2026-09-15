# -*- coding: utf-8 -*-
import time,uuid
from src.foundations.production_promotion_contracts import *
from production_promotion_policy import binding_hash,approval_freshness
class ProductionPromotionService:
    auto_promotion_enabled=False
    auto_activation_enabled=False
    def __init__(self,store):self.store=store
    @staticmethod
    def _payload(row):return {k:v for k,v in dict(row or {}).items() if k not in {'event_id','provider','kind','event','created_at'}}
    def _provider(self,p):
        x=str(p or '').upper()
        if x not in SUPPORTED_PROVIDERS:raise ValueError('PRODUCTION_PROMOTION_PROVIDER_UNSUPPORTED')
        return x
    def snapshot_canary_evidence(self,provider,**kw):
        p=self._provider(provider);req=['provider_canary_id','provider_object_id','target_id','payload_hash','asset_hash','receipt_id','health_snapshot_id']
        complete=all(str(kw.get(k) or '') for k in req) and str(kw.get('execution_mode') or '').upper()=='CANARY' and bool(kw.get('evidence_refs'))
        row={'canary_evidence_id':'PCE-'+uuid.uuid4().hex,'provider_canary_id':str(kw.get('provider_canary_id') or ''),'provider_object_id':str(kw.get('provider_object_id') or ''),'target_id':str(kw.get('target_id') or ''),'payload_hash':str(kw.get('payload_hash') or ''),'asset_hash':str(kw.get('asset_hash') or ''),'execution_mode':str(kw.get('execution_mode') or '').upper(),'delivery_state':str(kw.get('delivery_state') or ''),'processing_state':str(kw.get('processing_state') or ''),'visibility_state':str(kw.get('visibility_state') or ''),'receipt_id':str(kw.get('receipt_id') or ''),'health_snapshot_id':str(kw.get('health_snapshot_id') or ''),'verified_at':kw.get('verified_at',time.time()),'evidence_refs':list(kw.get('evidence_refs') or []),'complete':bool(complete)}
        return self.store.append(p,'CANARY_EVIDENCE','CANARY_EVIDENCE_SNAPSHOTTED',**row)
    def eligibility_check(self,provider,**c):
        p=self._provider(provider);ev=self.store.get_canary_evidence(str(c.get('canary_evidence_id') or ''))
        checks={'canary':c.get('provider_canary_state')=='CANARY_VERIFIED','evidence':bool(ev and ev.get('complete')),'receipt':bool(c.get('phase6_9_receipt_verified')),'reconciliation':not bool(c.get('phase6_9_reconciliation_required')),'health':bool(c.get('phase6_8_health_fresh')) and bool(c.get('phase6_8_production_eligible')),'emergency':not bool(c.get('emergency_stop')),'suspension':not bool(c.get('provider_suspended')),'critical_drift':not bool(c.get('critical_drift'))}
        ok=all(checks.values());self.store.append(p,'ELIGIBILITY','PROMOTION_ELIGIBLE' if ok else 'PROMOTION_BLOCKED',checks=checks,canary_evidence_id=str(c.get('canary_evidence_id') or ''))
        self.store.append(p,'AUDIT','PROMOTION_ELIGIBILITY_CHECKED',eligible=ok)
        return {'eligible':ok,'checks':checks,'state':'ELIGIBLE' if ok else 'BLOCKED'}
    def _fingerprint(self,p,eid,kw):return binding_hash({'provider':p,'canary_evidence_id':eid,'production_target_id':str(kw.get('production_target_id') or ''),'production_payload_hash':str(kw.get('production_payload_hash') or ''),'production_asset_hash':str(kw.get('production_asset_hash') or ''),'production_visibility':str(kw.get('production_visibility') or ''),'production_posting_mode':str(kw.get('production_posting_mode') or '')})
    def request_promotion(self,provider,requester_id,requester_role,canary_evidence_id,**kw):
        p=self._provider(provider)
        if requester_role not in REQUEST_ROLES:raise ValueError('PROMOTION_REQUEST_AUTHORITY_REQUIRED')
        ev=self.store.get_canary_evidence(canary_evidence_id)
        if not ev or not ev.get('complete'):raise ValueError('CANARY_EVIDENCE_INVALID')
        fp=self._fingerprint(p,canary_evidence_id,kw)
        for x in reversed(self.store.evidence(provider=p,kind='REQUEST')):
            if x.get('request_fingerprint')==fp and x.get('status')=='REQUESTED':return x
        now=time.time();row={'promotion_request_id':'PPR-'+uuid.uuid4().hex,'requested_by':str(requester_id),'requester_role':requester_role,'requested_at':now,'reason':str(kw.get('reason') or ''),'canary_evidence_id':canary_evidence_id,'health_snapshot_id':ev.get('health_snapshot_id'),'receipt_id':ev.get('receipt_id'),'production_target_id':str(kw.get('production_target_id') or ''),'production_payload_hash':str(kw.get('production_payload_hash') or ''),'production_asset_hash':str(kw.get('production_asset_hash') or ''),'production_visibility':str(kw.get('production_visibility') or ''),'production_posting_mode':str(kw.get('production_posting_mode') or ''),'credential_reference':str(kw.get('credential_reference') or ''),'scope_snapshot':list(kw.get('scope_snapshot') or []),'request_version':PRODUCTION_PROMOTION_VERSION,'expires_at':now+float(kw.get('expires_in_seconds') or 86400),'request_fingerprint':fp,'status':'REQUESTED'}
        return self.store.append(p,'REQUEST','PROMOTION_REQUESTED',**row)
    def _binding_from_request(self,p,r):return {'provider':p,'production_target_id':r.get('production_target_id'),'production_payload_hash':r.get('production_payload_hash'),'production_asset_hash':r.get('production_asset_hash'),'production_visibility':r.get('production_visibility'),'production_posting_mode':r.get('production_posting_mode'),'canary_evidence_id':r.get('canary_evidence_id'),'receipt_id':r.get('receipt_id'),'health_snapshot_id':r.get('health_snapshot_id'),'promotion_request_id':r.get('promotion_request_id'),'credential_reference':r.get('credential_reference'),'scope_snapshot':r.get('scope_snapshot') or []}
    def approve_promotion(self,provider,request_id,approver_id,approver_role):
        p=self._provider(provider);r=self.store.get_request(request_id)
        if not r or r.get('provider')!=p:raise ValueError('PROMOTION_REQUEST_NOT_FOUND')
        if approver_role not in APPROVE_ROLES:raise ValueError('PROMOTION_APPROVAL_AUTHORITY_REQUIRED')
        if str(r.get('requested_by'))==str(approver_id):raise ValueError('SELF_APPROVAL_FORBIDDEN')
        for old in self.store.active_approvals(p):self.store.append(p,'APPROVAL','PROMOTION_SUPERSEDED',**{**self._payload(old),'status':'SUPERSEDED','superseded_by_request_id':request_id})
        b=self._binding_from_request(p,r);now=time.time();row={'promotion_approval_id':'PPA-'+uuid.uuid4().hex,'promotion_request_id':request_id,'approved_by':str(approver_id),'approved_at':now,'approval_reason':'','binding':b,'binding_hash':binding_hash(b),'expires_at':r.get('expires_at'),'status':'APPROVED'}
        return self.store.append(p,'APPROVAL','PROMOTION_APPROVED',**row)
    def reject_promotion(self,provider,request_id,actor_id,actor_role,reason=''):
        p=self._provider(provider)
        if actor_role!='CEO':raise ValueError('PROMOTION_REJECT_AUTHORITY_REQUIRED')
        r=self.store.get_request(request_id)
        if not r:raise ValueError('PROMOTION_REQUEST_NOT_FOUND')
        return self.store.append(p,'REQUEST','PROMOTION_REJECTED',**{**self._payload(r),'status':'REJECTED','rejected_by':actor_id,'reason':reason})
    def revoke_approval(self,approval_id,actor_id,actor_role,reason=''):
        a=self.store.get_approval(approval_id)
        if not a:raise ValueError('PROMOTION_APPROVAL_NOT_FOUND')
        if actor_role not in REVOKE_ROLES:raise ValueError('PROMOTION_REVOKE_AUTHORITY_REQUIRED')
        return self.store.append(a.get('provider'),'APPROVAL','PROMOTION_REVOKED',**{**self._payload(a),'status':'REVOKED','revoked_by':actor_id,'revoke_reason':reason})
    def detect_promotion_drift(self,approval_id,**current):
        a=self.store.get_approval(approval_id)
        if not a:raise ValueError('PROMOTION_APPROVAL_NOT_FOUND')
        b=a.get('binding') or {};keys=('production_target_id','production_payload_hash','production_asset_hash','production_visibility','production_posting_mode','credential_reference','scope_snapshot','health_snapshot_id');diff=[k for k in keys if (b.get(k) or [] if k=='scope_snapshot' else b.get(k) or '')!=(current.get(k) or [] if k=='scope_snapshot' else current.get(k) or '')]
        if diff:self.store.append(a.get('provider'),'ALERT','PROMOTION_DRIFT_DETECTED',promotion_approval_id=approval_id,drift_fields=diff,reapproval_required=True)
        return {'drifted':bool(diff),'drift_fields':diff,'reapproval_required':bool(diff)}
    def preflight_a(self,provider,**c):
        role=c.get('requester_role');base=self.eligibility_check(provider,**c);checks=dict(base['checks']);checks['request_authority']=role in REQUEST_ROLES;ok=all(checks.values());self.store.append(self._provider(provider),'PREFLIGHT','PROMOTION_PREFLIGHT_PASSED' if ok else 'PROMOTION_PREFLIGHT_BLOCKED',stage='A',checks=checks);return {'eligible':ok,'checks':checks,'stage':'A'}
    def preflight_b(self,provider,approval_id,**c):
        p=self._provider(provider);a=self.store.get_approval(approval_id)
        if not a or a.get('provider')!=p:raise ValueError('PROMOTION_APPROVAL_NOT_FOUND')
        freshness=approval_freshness(a.get('approved_at'),a.get('expires_at'));drift=binding_hash(c.get('current_binding') or {})!=a.get('binding_hash')
        checks={'approval':a.get('status')=='APPROVED','freshness':freshness!='APPROVAL_EXPIRED','binding':not drift,'health':bool(c.get('phase6_8_health_fresh')) and bool(c.get('phase6_8_production_eligible')),'receipt':bool(c.get('phase6_9_receipt_verified')),'reconciliation':not bool(c.get('phase6_9_reconciliation_required')),'critical_drift':not bool(c.get('critical_drift')),'global_state':c.get('global_state')=='PRODUCTION_ENABLED','provider_state':c.get('provider_state')=='READY_FOR_PRODUCTION','emergency':not bool(c.get('emergency_stop')),'suspension':not bool(c.get('provider_suspended'))}
        ok=all(checks.values());self.store.append(p,'PREFLIGHT','PROMOTION_PREFLIGHT_PASSED' if ok else 'PROMOTION_PREFLIGHT_BLOCKED',stage='B',checks=checks,promotion_approval_id=approval_id);return {'eligible':ok,'checks':checks,'stage':'B','approval_freshness':freshness}
    def handoff(self,provider,approval_id,preflight):
        p=self._provider(provider);a=self.store.get_approval(approval_id);ok=bool(a and a.get('provider')==p and preflight.get('eligible'));row={'promotion_approval_id':approval_id,'ready_for_production':ok,'phase6_1_authority_required':True,'production_activated':False};self.store.append(p,'HANDOFF','PRODUCTION_HANDOFF_READY' if ok else 'PRODUCTION_HANDOFF_REJECTED',**row);return row
    def read_model(self):
        rows=[]
        for p in SUPPORTED_PROVIDERS:
            ev=self.store.evidence(provider=p);req=next((x for x in reversed(ev) if x.get('kind')=='REQUEST'),None);app=next((x for x in reversed(ev) if x.get('kind')=='APPROVAL'),None);can=next((x for x in reversed(ev) if x.get('kind')=='CANARY_EVIDENCE'),None);handoff=next((x for x in reversed(ev) if x.get('kind')=='HANDOFF'),None);rows.append({'provider':p,'canary_evidence_id':(can or {}).get('canary_evidence_id'),'promotion_request_id':(req or {}).get('promotion_request_id'),'approval_state':(app or {}).get('status','NOT_REQUESTED'),'promotion_approval_id':(app or {}).get('promotion_approval_id'),'ready_for_production':bool((handoff or {}).get('ready_for_production'))})
        return {'providers':rows,'summary':{'canary_verified':sum(bool(x['canary_evidence_id']) for x in rows),'promotion_requested':sum(bool(x['promotion_request_id']) for x in rows),'approved':sum(x['approval_state']=='APPROVED' for x in rows),'ready_for_production':sum(x['ready_for_production'] for x in rows)}}
