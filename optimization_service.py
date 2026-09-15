# -*- coding: utf-8 -*-
from __future__ import annotations
import hashlib,json
from datetime import datetime,timezone,timedelta
from src.foundations.optimization_contracts import *
from optimization_authority import resolve_required_authority,evaluate_authority_decision,validate_approver_identity
from optimization_executor import build_execution_idempotency_key,apply_allowlisted_internal_action,restore_allowlisted_internal_action
from optimization_verifier import verify_internal_action

PROPOSAL_TTL_HOURS=48
APPROVAL_TTL_HOURS=24

RECOMMENDATION_ACTION_MAP={
    'CHANNEL_FOCUS_REVIEW':('CHANNEL_PRIORITY_ADJUSTMENT',{'field':'channel_review_priority','value':'HIGH'}),
    'CHANNEL_REDUCTION_REVIEW':('CHANNEL_PRIORITY_ADJUSTMENT',{'field':'channel_review_priority','value':'LOW'}),
    'CONTENT_PATTERN_REVIEW':('CONTENT_REVIEW_FLAG',{'field':'content_review_flag','value':True}),
    'CONTENT_REFRESH_REVIEW':('CONTENT_REVIEW_FLAG',{'field':'content_review_flag','value':True}),
    'FUNNEL_BOTTLENECK_REVIEW':('CAMPAIGN_REVIEW_FLAG',{'field':'campaign_followup_flag','value':True}),
    'LEAD_QUALITY_REVIEW':('CAMPAIGN_REVIEW_FLAG',{'field':'campaign_followup_flag','value':True}),
    'COST_EFFICIENCY_REVIEW':('BUDGET_REVIEW_PROPOSAL',{'field':'budget_review_proposal','value':True}),
    'ROI_IMPROVEMENT_REVIEW':('BUDGET_REVIEW_PROPOSAL',{'field':'budget_review_proposal','value':True}),
    'CAMPAIGN_GOAL_ALIGNMENT_REVIEW':('CAMPAIGN_PRIORITY_ADJUSTMENT',{'field':'campaign_review_priority','value':'HIGH'}),
    'DATA_QUALITY_REVIEW':('CAMPAIGN_REVIEW_FLAG',{'field':'campaign_followup_flag','value':True}),
}


def _now_dt(): return datetime.now(timezone.utc)
def _iso(dt): return dt.astimezone(timezone.utc).isoformat()
def _parse(value):
    if not value:return None
    return datetime.fromisoformat(str(value).replace('Z','+00:00')).astimezone(timezone.utc)
def _hash(payload): return hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(',',':'),default=str).encode()).hexdigest()


def build_action_hash(optimization):
    return _hash({k:optimization.get(k) for k in ('action_type','campaign_id','scope_type','scope_ref','proposed_change')})
def build_evidence_hash(optimization):
    return _hash({'recommendation_id':optimization.get('recommendation_id'),'recommendation_fingerprint':optimization.get('recommendation_fingerprint'),'recommendation_version':optimization.get('recommendation_version'),'evidence_snapshot_ids':sorted(optimization.get('evidence_snapshot_ids') or [])})
def build_impact_preview_hash(preview): return _hash(preview or {})


def is_approval_expired(approval,now=None):
    if not approval:return True
    when=now or _now_dt(); exp=_parse(approval.get('expires_at')); return exp is None or when>=exp


def map_recommendation_to_action(recommendation):
    kind=str(recommendation.get('recommendation_type') or '')
    if kind not in RECOMMENDATION_ACTION_MAP: raise ValueError('UNSUPPORTED_ACTION')
    action,change=RECOMMENDATION_ACTION_MAP[kind]
    return {'action_type':action,'proposed_change':dict(change),'scope_type':recommendation.get('scope_type') or 'CAMPAIGN','scope_ref':recommendation.get('scope_ref') or 'CAMPAIGN'}


def classify_optimization_impact(action_type,preview=None):
    action=validate_action_type(action_type)
    if action=='BUDGET_REVIEW_PROPOSAL':return 'HIGH_IMPACT'
    if action in {'CAMPAIGN_PRIORITY_ADJUSTMENT','CHANNEL_PRIORITY_ADJUSTMENT'}:return 'MEDIUM_IMPACT'
    return 'LOW_IMPACT'

class OptimizationService:
    def __init__(self,base_store,optimization_store,recommendation_store,recommendation_service=None):
        self.base_store=base_store;self.store=optimization_store;self.recommendation_store=recommendation_store;self.recommendation_service=recommendation_service

    def _recommendation_snapshot(self,recommendation_id):
        rid=str(recommendation_id); rows=[x for x in self.recommendation_store.list_snapshots() if str(x.get('recommendation_id'))==rid]
        if not rows:raise ValueError('RECOMMENDATION_MISSING')
        snap=rows[-1]; cur=self.recommendation_store.get_current(rid)
        if cur:snap={**snap,'status':cur.get('status',snap.get('status')),'recommendation_fingerprint':cur.get('recommendation_fingerprint',snap.get('recommendation_fingerprint'))}
        return snap

    def build_recommendation_binding(self,recommendation):
        return {'recommendation_id':str(recommendation['recommendation_id']),'recommendation_fingerprint':str(recommendation.get('recommendation_fingerprint') or ''),'recommendation_version':str(recommendation.get('analysis_version') or 'MARKETING_RECOMMENDATION/v1'),'evidence_snapshot_ids':sorted(str(x) for x in (recommendation.get('evidence_snapshot_ids') or []))}

    def validate_recommendation_binding(self,binding,current=None):
        try: rec=current or self._recommendation_snapshot(binding['recommendation_id'])
        except ValueError:return {'valid':False,'reason':'RECOMMENDATION_MISSING'}
        status=str(rec.get('status') or '')
        if status=='EXPIRED':return {'valid':False,'reason':'RECOMMENDATION_EXPIRED'}
        if status=='SUPERSEDED':return {'valid':False,'reason':'RECOMMENDATION_SUPERSEDED'}
        if status=='DISMISSED':return {'valid':False,'reason':'RECOMMENDATION_DISMISSED'}
        current_binding=self.build_recommendation_binding(rec)
        if current_binding!=binding:return {'valid':False,'reason':'EVIDENCE_DRIFT','current_binding':current_binding}
        return {'valid':True,'reason':'','current_binding':current_binding}

    def create_optimization_proposal(self,recommendation_id,*,requested_by,requested_role):
        rec=self._recommendation_snapshot(recommendation_id); valid=self.validate_recommendation_binding(self.build_recommendation_binding(rec),rec)
        if not valid['valid']:raise ValueError(valid['reason'])
        mapped=map_recommendation_to_action(rec); now=_now_dt()
        row={'campaign_id':str(rec['campaign_id']),'recommendation_id':str(recommendation_id),'recommendation_fingerprint':rec['recommendation_fingerprint'],'recommendation_version':rec.get('analysis_version') or 'MARKETING_RECOMMENDATION/v1','evidence_snapshot_ids':rec.get('evidence_snapshot_ids') or [], 'recommendation_authority_requirement':str(rec.get('authority_requirement') or 'NONE'), 'recommendation_risk_level':str(rec.get('risk_level') or 'LOW'), **mapped,'requester_id':str(requested_by),'requester_role':str(requested_role).upper(),'status':'PROPOSED','execution_mode':'INTERNAL_ONLY','proposal_expires_at':_iso(now+timedelta(hours=PROPOSAL_TTL_HOURS))}
        row['action_hash']=build_action_hash(row);row['evidence_hash']=build_evidence_hash(row)
        state=self.store.create_state(row); oid=state['optimization_id']
        self.store.append_snapshot(oid,row['campaign_id'],'PROPOSED',row);self.store.append_audit(oid,row['campaign_id'],'OPTIMIZATION_PROPOSED',{'recommendation_id':recommendation_id,'action_type':row['action_type']})
        return self.get_optimization_detail(oid)

    def _snapshot_payload(self,oid):
        detail=self.get_optimization_detail(oid)
        return {k:v for k,v in detail.items() if k not in {'snapshots','audit'}}

    def _transition(self,oid,target,event_type,payload=None):
        state=self.store.get_state(oid)
        if not state:raise ValueError('OPTIMIZATION_NOT_FOUND')
        require_optimization_transition(state['status'],target)
        updated=self.store.update_state(oid,status=target)
        self.store.append_snapshot(oid,updated['campaign_id'],target,{'status':target,**(payload or {})});self.store.append_audit(oid,updated['campaign_id'],event_type,payload or {})
        return updated

    def build_impact_preview(self,optimization_id):
        st=self.store.get_state(optimization_id)
        if not st:raise ValueError('OPTIMIZATION_NOT_FOUND')
        if st['status']=='PROPOSED':self._transition(optimization_id,'UNDER_REVIEW','OPTIMIZATION_REVIEW_STARTED')
        elif st['status']!='UNDER_REVIEW':raise ValueError('OPTIMIZATION_STATE_INVALID_FOR_PREVIEW')
        detail=self.get_optimization_detail(optimization_id);current=self.store.get_internal_target(st['campaign_id'],st['scope_type'],st['scope_ref'])
        proposed=dict(current); field=detail['proposed_change']['field']; value=detail['proposed_change']['value']; proposed[field]=1 if isinstance(current.get(field),int) and isinstance(value,bool) and value else 0 if isinstance(current.get(field),int) and isinstance(value,bool) else value
        preview={'current_state':current,'proposed_state':proposed,'changed_fields':[field],'affected_scope':{'scope_type':st['scope_type'],'scope_ref':st['scope_ref']},'expected_objective':'GOVERNED_INTERNAL_REVIEW','supporting_evidence':detail.get('evidence_snapshot_ids') or [],'conflicting_evidence':[],'reversibility':'REVERSIBLE','external_impact':'NONE','execution_mode':'INTERNAL_ONLY'}
        impact=classify_optimization_impact(st['action_type'],preview);preview['impact_level']=impact
        action_authority=resolve_required_authority(st['action_type'],impact); rec_authority=str(detail.get('recommendation_authority_requirement') or 'NONE').upper(); rank={'NONE':0,'MARKETING_MANAGER':1,'CEO':2,'BLOCKED':99}
        preview['required_authority']=rec_authority if rank.get(rec_authority,0)>rank.get(action_authority,0) else action_authority
        ph=build_impact_preview_hash(preview);self.store.update_state(optimization_id,impact_preview_hash=ph,impact_level=impact,required_authority=preview['required_authority'])
        self._transition(optimization_id,'IMPACT_PREVIEW_READY','OPTIMIZATION_IMPACT_PREVIEW_CREATED',{'impact_preview':preview,'impact_preview_hash':ph})
        return preview

    def request_optimization_approval(self,optimization_id,*,actor_id,actor_role):
        st=self.store.get_state(optimization_id)
        if not st or st['status']!='IMPACT_PREVIEW_READY':raise ValueError('IMPACT_PREVIEW_REQUIRED')
        updated=self._transition(optimization_id,'AWAITING_APPROVAL','OPTIMIZATION_APPROVAL_REQUESTED',{'actor_id':actor_id,'actor_role':actor_role,'required_authority':st['required_authority']})
        return updated

    def _proposal_binding(self,st):
        rec=self._recommendation_snapshot(st['recommendation_id']); binding=self.build_recommendation_binding(rec)
        detail=self.get_optimization_detail(st['optimization_id'])
        return rec,binding,detail

    def approve_optimization(self,optimization_id,*,approver_id,approver_role,note=''):
        st=self.store.get_state(optimization_id)
        if not st or st['status']!='AWAITING_APPROVAL':raise ValueError('OPTIMIZATION_NOT_AWAITING_APPROVAL')
        if st['required_authority']=='BLOCKED':raise ValueError('AUTHORITY_DENIED')
        self_guard=validate_approver_identity(requester_id=st['requester_id'],approver_id=approver_id,risk_level=st['impact_level'])
        if not self_guard['ok']:raise ValueError(self_guard['reason'])
        authority=evaluate_authority_decision(required_role=st['required_authority'],actor_role=approver_role)
        if not authority['allowed']:raise ValueError(authority['reason'])
        rec,binding,detail=self._proposal_binding(st); validity=self.validate_recommendation_binding(binding,rec)
        if not validity['valid']:raise ValueError(validity['reason'])
        now=_now_dt(); approval=self.store.append_approval({'optimization_id':optimization_id,'approver_role':str(approver_role).upper(),'approver_id':str(approver_id),'decision':'APPROVED','note':note,'approved_action_hash':st['action_hash'],'approved_evidence_hash':st['evidence_hash'],'approved_impact_preview_hash':st['impact_preview_hash'],'expires_at':_iso(now+timedelta(hours=APPROVAL_TTL_HOURS))})
        self.store.update_state(optimization_id,current_approval_id=approval['approval_id']);self._transition(optimization_id,'APPROVED','OPTIMIZATION_APPROVED',{'approval_id':approval['approval_id'],'approver_role':approver_role})
        return approval

    def reject_optimization(self,optimization_id,*,approver_id,approver_role,note=''):
        st=self.store.get_state(optimization_id)
        if not st or st['status']!='AWAITING_APPROVAL':raise ValueError('OPTIMIZATION_NOT_AWAITING_APPROVAL')
        authority=evaluate_authority_decision(required_role=st['required_authority'],actor_role=approver_role)
        if not authority['allowed']:raise ValueError(authority['reason'])
        now=_now_dt(); approval=self.store.append_approval({'optimization_id':optimization_id,'approver_role':str(approver_role).upper(),'approver_id':str(approver_id),'decision':'REJECTED','note':note,'approved_action_hash':st['action_hash'],'approved_evidence_hash':st['evidence_hash'],'approved_impact_preview_hash':st['impact_preview_hash'],'expires_at':_iso(now+timedelta(hours=APPROVAL_TTL_HOURS))})
        self.store.update_state(optimization_id,current_approval_id=approval['approval_id']);self._transition(optimization_id,'REJECTED','OPTIMIZATION_REJECTED',{'approval_id':approval['approval_id']});return approval

    def revoke_optimization_approval(self,optimization_id,*,approver_id,approver_role,note=''):
        st=self.store.get_state(optimization_id)
        if not st or st['status'] not in {'APPROVED','EXECUTION_READY'}:raise ValueError('OPTIMIZATION_APPROVAL_NOT_REVOCABLE')
        current=self.store.get_approval(st['current_approval_id'])
        if not current:raise ValueError('APPROVAL_REQUIRED')
        authority=evaluate_authority_decision(required_role=st['required_authority'],actor_role=approver_role)
        if not authority['allowed']:raise ValueError(authority['reason'])
        rev=self.store.append_approval({'optimization_id':optimization_id,'approver_role':str(approver_role).upper(),'approver_id':str(approver_id),'decision':'REVOKED','note':note,'approved_action_hash':st['action_hash'],'approved_evidence_hash':st['evidence_hash'],'approved_impact_preview_hash':st['impact_preview_hash'],'expires_at':current['expires_at']})
        self.store.update_state(optimization_id,current_approval_id=rev['approval_id']);self._transition(optimization_id,'AWAITING_APPROVAL','OPTIMIZATION_APPROVAL_REVOKED',{'approval_id':rev['approval_id']});return rev

    def detect_optimization_conflict(self,proposal):
        terminal={'VERIFIED','ROLLED_BACK','REJECTED','CANCELLED','EXPIRED','SUPERSEDED','FAILED'}
        for x in self.store.list_states(proposal['campaign_id']):
            if x['optimization_id']==proposal.get('optimization_id') or x['status'] in terminal:continue
            if (x['scope_type'],x['scope_ref'],x['action_type'])==(proposal['scope_type'],proposal['scope_ref'],proposal['action_type']):return {'conflict':True,'optimization_id':x['optimization_id']}
        return {'conflict':False,'optimization_id':''}

    def revalidate_execution_evidence(self,optimization_id):
        st=self.store.get_state(optimization_id)
        if not st:raise ValueError('OPTIMIZATION_NOT_FOUND')
        rec=self._recommendation_snapshot(st['recommendation_id']);binding=self.build_recommendation_binding(rec)
        detail=self.get_optimization_detail(optimization_id); expected={'recommendation_id':detail['recommendation_id'],'recommendation_fingerprint':detail['recommendation_fingerprint'],'recommendation_version':detail['recommendation_version'],'evidence_snapshot_ids':sorted(detail.get('evidence_snapshot_ids') or [])}
        valid=self.validate_recommendation_binding(expected,rec)
        if not valid['valid']:return {'valid':False,'reason':valid['reason']}
        if build_action_hash(detail)!=st['action_hash']:return {'valid':False,'reason':'ACTION_HASH_DRIFT'}
        if build_evidence_hash(detail)!=st['evidence_hash']:return {'valid':False,'reason':'EVIDENCE_DRIFT'}
        preview=detail.get('impact_preview') or {}
        if not preview or build_impact_preview_hash(preview)!=st['impact_preview_hash']:return {'valid':False,'reason':'IMPACT_PREVIEW_DRIFT'}
        return {'valid':True,'reason':''}

    def evaluate_execution_eligibility(self,optimization_id,*,actor_id,actor_role):
        st=self.store.get_state(optimization_id)
        if not st:return {'state':'BLOCKED','blocked_reasons':['RECOMMENDATION_MISSING']}
        reasons=[]; now=_now_dt()
        if st['status'] not in {'APPROVED','EXECUTION_READY'}:reasons.append('INVALID_STATE')
        if _parse(st['proposal_expires_at']) and now>=_parse(st['proposal_expires_at']):reasons.append('OPTIMIZATION_EXPIRED')
        if st['execution_mode']!='INTERNAL_ONLY':reasons.append('EXTERNAL_ACTION_BLOCKED')
        if st['impact_level']=='CRITICAL_IMPACT':reasons.append('CRITICAL_IMPACT_BLOCKED')
        try:validate_action_type(st['action_type'])
        except ValueError:reasons.append('UNSUPPORTED_ACTION')
        approval=self.store.get_approval(st['current_approval_id']) if st['current_approval_id'] else None
        if not approval:reasons.append('APPROVAL_REQUIRED')
        elif approval['decision']=='REVOKED':reasons.append('APPROVAL_REVOKED')
        elif approval['decision']!='APPROVED':reasons.append('APPROVAL_REQUIRED')
        elif is_approval_expired(approval,now):reasons.append('APPROVAL_EXPIRED')
        elif approval['approved_action_hash']!=st['action_hash']:reasons.append('ACTION_HASH_DRIFT')
        elif approval['approved_evidence_hash']!=st['evidence_hash']:reasons.append('EVIDENCE_DRIFT')
        elif approval['approved_impact_preview_hash']!=st['impact_preview_hash']:reasons.append('IMPACT_PREVIEW_DRIFT')
        drift=self.revalidate_execution_evidence(optimization_id)
        if not drift['valid']:reasons.append(drift['reason'])
        actor=str(actor_role or '').upper()
        if actor not in {'OPERATOR','MARKETING_MANAGER','CEO'}:reasons.append('AUTHORITY_DENIED')
        conflict=self.detect_optimization_conflict(st)
        if conflict['conflict']:reasons.append('OPTIMIZATION_CONFLICT')
        return {'state':'BLOCKED' if reasons else 'ELIGIBLE','blocked_reasons':list(dict.fromkeys(reasons)),'approval_id':approval['approval_id'] if approval else ''}

    def execute_approved_optimization(self,optimization_id,*,actor_id,actor_role):
        eligibility=self.evaluate_execution_eligibility(optimization_id,actor_id=actor_id,actor_role=actor_role)
        st=self.store.get_state(optimization_id)
        if eligibility['state']!='ELIGIBLE':
            self.store.append_audit(optimization_id,st['campaign_id'],'OPTIMIZATION_EXECUTION_BLOCKED',{'blocked_reasons':eligibility['blocked_reasons']});raise ValueError('OPTIMIZATION_EXECUTION_BLOCKED:'+','.join(eligibility['blocked_reasons']))
        if st['status']=='APPROVED':st=self._transition(optimization_id,'EXECUTION_READY','OPTIMIZATION_EXECUTION_READY')
        approval=self.store.get_approval(st['current_approval_id']);key=build_execution_idempotency_key(optimization_id,st['action_hash'],approval['approval_id'])
        existing=self.store.get_execution_by_key(key)
        if existing:return {**existing,'idempotent_replay':True}
        self._transition(optimization_id,'EXECUTING','OPTIMIZATION_EXECUTION_STARTED',{'actor_id':actor_id})
        detail=self.get_optimization_detail(optimization_id)
        try: result=apply_allowlisted_internal_action(self.store,detail)
        except Exception as exc:
            self._transition(optimization_id,'FAILED','OPTIMIZATION_EXECUTION_FAILED',{'error':type(exc).__name__});raise
        receipt=self.store.append_execution_receipt({'optimization_id':optimization_id,'action_type':st['action_type'],'execution_mode':'INTERNAL_ONLY','before_state':result['before_state'],'after_state':result['after_state'],'applied':True,'idempotency_key':key,'executed_by':str(actor_id),'verification_required':True,'rollback_available':bool(result['rollback_available'])})
        self._transition(optimization_id,'APPLIED','OPTIMIZATION_EXECUTION_COMPLETED',{'execution_receipt_id':receipt['execution_receipt_id']});self._transition(optimization_id,'VERIFICATION_REQUIRED','OPTIMIZATION_VERIFICATION_STARTED')
        return receipt

    def verify_optimization_execution(self,optimization_id):
        st=self.store.get_state(optimization_id)
        if not st or st['status']!='VERIFICATION_REQUIRED':raise ValueError('VERIFICATION_NOT_REQUIRED')
        receipts=[x for x in self.store.list_execution_receipts(optimization_id) if x.get('receipt_type')=='EXECUTION']
        if not receipts:raise ValueError('EXECUTION_RECEIPT_MISSING')
        detail=self.get_optimization_detail(optimization_id);result=verify_internal_action(self.store,detail,receipts[-1])
        if result['verified']:
            self._transition(optimization_id,'VERIFIED','OPTIMIZATION_VERIFIED',result);return result
        self._transition(optimization_id,'ROLLBACK_REQUIRED','OPTIMIZATION_VERIFICATION_FAILED',result);return result

    def rollback_optimization(self,optimization_id,*,actor_id,actor_role):
        st=self.store.get_state(optimization_id)
        if not st or st['status']!='ROLLBACK_REQUIRED':raise ValueError('ROLLBACK_NOT_REQUIRED')
        authority=evaluate_authority_decision(required_role=st['required_authority'],actor_role=actor_role)
        if not authority['allowed']:raise ValueError(authority['reason'])
        receipts=[x for x in self.store.list_execution_receipts(optimization_id) if x.get('receipt_type')=='EXECUTION']
        if not receipts or not receipts[-1].get('rollback_available'):raise ValueError('ROLLBACK_UNAVAILABLE')
        self.store.append_audit(optimization_id,st['campaign_id'],'OPTIMIZATION_ROLLBACK_REQUESTED',{'actor_id':actor_id})
        detail=self.get_optimization_detail(optimization_id);after=restore_allowlisted_internal_action(self.store,detail,receipts[-1]['before_state'])
        key='rollback:'+receipts[-1]['idempotency_key']; rb=self.store.get_execution_by_key(key)
        if not rb: rb=self.store.append_execution_receipt({'optimization_id':optimization_id,'action_type':st['action_type'],'execution_mode':'INTERNAL_ONLY','before_state':receipts[-1]['after_state'],'after_state':after,'applied':True,'idempotency_key':key,'executed_by':actor_id,'verification_required':False,'rollback_available':False,'receipt_type':'ROLLBACK'})
        self._transition(optimization_id,'ROLLED_BACK','OPTIMIZATION_ROLLBACK_COMPLETED',{'execution_receipt_id':rb['execution_receipt_id']});return rb

    def expire_stale_optimizations(self,now=None):
        when=now or _now_dt(); expired=[]
        for st in self.store.list_states():
            if st['status'] in {'VERIFIED','ROLLED_BACK','REJECTED','CANCELLED','EXPIRED','SUPERSEDED'}:continue
            if _parse(st['proposal_expires_at']) and when>=_parse(st['proposal_expires_at']):
                if validate_optimization_transition(st['status'],'EXPIRED'):
                    self._transition(st['optimization_id'],'EXPIRED','OPTIMIZATION_EXPIRED');expired.append(st['optimization_id'])
        return expired

    def supersede_for_recommendation(self,recommendation_id):
        out=[]
        for st in self.store.list_states():
            if st['recommendation_id']==str(recommendation_id) and st['status'] not in {'VERIFIED','ROLLED_BACK','REJECTED','CANCELLED','EXPIRED','SUPERSEDED'} and validate_optimization_transition(st['status'],'SUPERSEDED'):
                self._transition(st['optimization_id'],'SUPERSEDED','OPTIMIZATION_SUPERSEDED');out.append(st['optimization_id'])
        return out

    def get_campaign_optimizations(self,campaign_id):
        return {'campaign_id':str(campaign_id),'items':[self.get_optimization_detail(x['optimization_id']) for x in self.store.list_states(campaign_id)],'execution_mode':'INTERNAL_ONLY','human_approval':'REQUIRED','external_optimization':'BLOCKED'}

    def get_optimization_detail(self,optimization_id):
        st=self.store.get_state(optimization_id)
        if not st:raise ValueError('OPTIMIZATION_NOT_FOUND')
        snaps=self.store.list_snapshots(optimization_id); payload={}
        for s in snaps:
            p=s.get('payload') or {}
            for k in ('recommendation_fingerprint','recommendation_version','evidence_snapshot_ids','proposed_change','recommendation_authority_requirement','recommendation_risk_level'):
                if k in p:payload[k]=p[k]
            if 'impact_preview' in p:payload['impact_preview']=p['impact_preview']
        return {**st,**payload,'approvals':self.store.list_approvals(optimization_id),'execution_receipts':self.store.list_execution_receipts(optimization_id),'audit':self.store.list_audit(optimization_id),'snapshots':snaps}
