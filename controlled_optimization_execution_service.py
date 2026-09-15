import hashlib, json, uuid
from datetime import datetime, timezone
from src.foundations.controlled_optimization_execution_contracts import *

class ControlledOptimizationExecutionService:
    version=VERSION
    def __init__(self,store): self.store=store
    def _stable(self,obj): return json.dumps(obj,sort_keys=True,separators=(',',':'),default=str)
    def _hash(self,obj): return hashlib.sha256(self._stable(obj).encode()).hexdigest()
    def _uuid(self,kind,obj): return str(uuid.uuid5(uuid.NAMESPACE_URL,f'{VERSION}:{kind}:{self._hash(obj)}'))
    def _now(self): return datetime.now(timezone.utc).isoformat()
    def _norm(self,x): return str(x or '').strip().upper().replace('-','_').replace(' ','_')
    def secret_pii_safe(self,payload): return not any(str(k).lower() in PII_SECRET_FIELDS for k in (payload or {}).keys())
    def authority_summary(self):
        return {'approval_authority':False,'guardrail_override_authority':False,'emergency_stop_disable_authority':False,'individual_eligibility_targeting':False,'execution_outside_handoff':False}
    def resource_authority(self): return {'employee_assignment':False,'employee_penalty':False,'capacity_allocation_only':True}
    def execution_model(self): return {'two_stage':True,'stages':['PREFLIGHT','MUTATION'],'readback_required':True,'external_transport_simulated_in_mvp':True}
    def canary_policy(self): return {'automatic_production_promotion':False,'canary_before_production_recommended':True}
    def rollback_authority(self): return {'autonomous_business_rollback':False,'policy_authorized_technical_rollback_only':True}
    def approval_expiry_semantics(self): return {'before_mutation':'BLOCK','after_mutation':'CONTINUE_VERIFICATION_RECONCILIATION'}
    def partial_execution_policy(self): return {'partial_is_success':False,'compensation_required_when_non_atomic':True,'manual_reconciliation_possible':True}

    def handoff_binding_valid(self,h):
        required=('execution_handoff_id','proposal_id','proposal_version','approval_id','approval_state','target','change_set','guardrails','rollback_plan','success_criteria','payload_hash')
        return all(h.get(k) not in (None,'',[]) for k in required) and h.get('phase7_10_required') is True and h.get('direct_execution') is False
    def _approval_expired(self,h):
        v=h.get('approval_expires_at') or h.get('expires_at')
        if not v: return True
        try: return datetime.fromisoformat(str(v).replace('Z','+00:00')) <= datetime.now(timezone.utc)
        except Exception: return True
    def content_binding_valid(self,h):
        t=h.get('target') or {}; c=h.get('current_target_state') or {}
        for k in ('content_version','asset_hash'):
            if t.get(k) is not None and c.get(k)!=t.get(k): return False
        return True
    def audience_safe(self,a):
        if not a: return True
        for k,v in a.items():
            if str(k).lower() in SENSITIVE_AUDIENCE_FIELDS and v not in (None,False,'',[]): return False
        return True
    def provider_capability_gate(self,h):
        action=self._norm((h.get('change_set') or {}).get('action_type'))
        caps={self._norm(x) for x in (h.get('provider_capabilities') or [])}
        return {'pass':action in ACTION_TYPES and action in caps,'action_type':action,'reason':None if action in caps else 'UNSUPPORTED_ACTION'}
    def environment_gate(self,h):
        env=self._norm(h.get('environment'))
        reasons=[]
        if env not in ENVIRONMENTS: reasons.append('UNKNOWN_ENVIRONMENT')
        if env=='PRODUCTION' and h.get('production_gate') is not True: reasons.append('PRODUCTION_GATE_REQUIRED')
        return {'pass':not reasons,'environment':env,'reasons':reasons}
    def validate_guardrails(self,h):
        c=h.get('change_set') or {}; g=h.get('guardrails') or {}; reasons=[]
        if self._norm(c.get('action_type'))=='BUDGET_TEST_CHANGE':
            try:
                current=float(c.get('current_value')); proposed=float(c.get('approved_value'))
                pct=abs(proposed-current)/current*100 if current else 100.0
                if pct>float(g.get('max_change_pct')): reasons.append('MAX_CHANGE_PCT')
                if proposed>float(g.get('campaign_spend_ceiling')): reasons.append('CAMPAIGN_SPEND_CEILING')
                if proposed>float(g.get('provider_spend_ceiling')): reasons.append('PROVIDER_SPEND_CEILING')
            except Exception: reasons.append('INVALID_BUDGET_GUARDRAIL')
        if not g.get('guardrail_version'): reasons.append('MISSING_GUARDRAIL_VERSION')
        return {'pass':not reasons,'reasons':reasons}
    def budget_exact_binding(self,h,requested_value):
        c=h.get('change_set') or {}
        if self._norm(c.get('action_type'))!='BUDGET_TEST_CHANGE': return False
        return requested_value==c.get('approved_value')
    def detect_drift(self,h,current):
        t=h.get('target') or {}; c=h.get('current_target_state') or {}; drift=[]
        approved=h.get('change_set') or {}
        if approved.get('current_value') is not None and current.get('current_value')!=approved.get('current_value'): drift.append('BUDGET_DRIFT')
        if t.get('content_version') is not None and current.get('content_version')!=t.get('content_version'): drift.append('CONTENT_DRIFT')
        if t.get('asset_hash') is not None and current.get('asset_hash')!=t.get('asset_hash'): drift.append('CONTENT_DRIFT')
        if t.get('audience_hash') is not None and current.get('audience_hash')!=t.get('audience_hash'): drift.append('AUDIENCE_DRIFT')
        if h.get('policy_version') and (h.get('guardrails') or {}).get('policy_version')!=h.get('policy_version'): drift.append('POLICY_DRIFT')
        if h.get('guardrail_version') and (h.get('guardrails') or {}).get('guardrail_version')!=h.get('guardrail_version'): drift.append('GUARDRAIL_DRIFT')
        return {'drift':bool(drift),'drift_types':sorted(set(drift))}
    def execution_eligibility(self,h):
        reasons=[]
        if not self.handoff_binding_valid(h): reasons.append('INVALID_HANDOFF_BINDING')
        if self._norm(h.get('approval_state'))!='APPROVED' or h.get('approval_revoked'): reasons.append('APPROVAL_INVALID')
        if self._approval_expired(h): reasons.append('APPROVAL_EXPIRED')
        if self._norm(h.get('proposal_status')) not in ('APPROVED','EXECUTION_READY'): reasons.append('PROPOSAL_NOT_EXECUTION_READY')
        if h.get('proposal_superseded'): reasons.append('PROPOSAL_SUPERSEDED')
        if self._norm(h.get('provider_health')) not in ('READY','HEALTHY','PASS','OK'): reasons.append('PROVIDER_UNHEALTHY')
        if h.get('provider_suspended'): reasons.append('PROVIDER_SUSPENDED')
        if h.get('emergency_stop'): reasons.append('EMERGENCY_STOP')
        if self._norm(h.get('reconciliation_state')) in ('UNKNOWN','RECONCILIATION_REQUIRED'): reasons.append('UNKNOWN_RECONCILIATION')
        if not self.provider_capability_gate(h)['pass']: reasons.append('UNSUPPORTED_ACTION')
        if not self.environment_gate(h)['pass']: reasons.extend(self.environment_gate(h)['reasons'])
        if not self.validate_guardrails(h)['pass']: reasons.append('GUARDRAIL_VIOLATION')
        if not self.content_binding_valid(h): reasons.append('CONTENT_DRIFT')
        if not self.audience_safe(h.get('audience') or h.get('target') or {}): reasons.append('SENSITIVE_TARGETING_VIOLATION')
        if not h.get('rollback_plan'): reasons.append('MISSING_ROLLBACK_PLAN')
        return {'eligible':not reasons,'reasons':sorted(set(reasons))}

    def from_handoff(self,h,requested_by='HUMAN_OPERATOR'):
        base={'proposal_id':h.get('proposal_id'),'proposal_version':h.get('proposal_version'),'handoff_id':h.get('execution_handoff_id'),'approval_id':h.get('approval_id'),'provider':(h.get('target') or {}).get('provider'),'target':h.get('target'),'change_set':h.get('change_set'),'payload_hash':h.get('payload_hash'),'guardrail_version':h.get('guardrail_version') or (h.get('guardrails') or {}).get('guardrail_version')}
        fingerprint=self._hash(base); eid=self._uuid('execution',base); target=h.get('target') or {}; change=h.get('change_set') or {}
        rec={'execution_id':eid,'execution_version':VERSION,'fingerprint':fingerprint,'proposal_id':h.get('proposal_id'),'proposal_version':h.get('proposal_version'),'handoff_id':h.get('execution_handoff_id'),'approval_id':h.get('approval_id'),'provider':target.get('provider'),'target_type':target.get('target_type'),'target_id':target.get('target_id'),'action_type':self._norm(change.get('action_type')),'change_set':dict(change),'pre_execution_state':dict(h.get('current_target_state') or {}),'expected_post_state':self._expected_post_state(h),'guardrail_snapshot':dict(h.get('guardrails') or {}),'rollback_plan':dict(h.get('rollback_plan') or {}),'success_criteria':dict(h.get('success_criteria') or {}),'payload_hash':h.get('payload_hash'),'target_hash':h.get('target_hash'),'approval_binding_hash':h.get('approval_binding_hash'),'status':'PREPARED','requested_by':requested_by,'executed_by':None,'created_at':self._now(),'started_at':None,'completed_at':None,'expires_at':h.get('expires_at'),'environment':self._norm(h.get('environment')),'upstream_handoff':dict(h)}
        out=self.store.upsert_execution(rec); self.store.append_event('OPTIMIZATION_EXECUTION_CREATED',{'execution_id':out['execution_id'],'proposal_id':out['proposal_id']}); return out
    def _expected_post_state(self,h):
        s=dict(h.get('current_target_state') or {}); c=h.get('change_set') or {}
        if self._norm(c.get('action_type'))=='BUDGET_TEST_CHANGE': s['current_value']=c.get('approved_value')
        return s
    def validate(self,execution_id,h):
        self.store.append_event('EXECUTION_VALIDATION_STARTED',{'execution_id':execution_id}); elig=self.execution_eligibility(h)
        e=self.store.get(execution_id); e['status']='VALIDATING' if elig['eligible'] else 'BLOCKED'; e['validation']=elig; self.store.replace(execution_id,e)
        self.store.append_event('EXECUTION_VALIDATION_PASSED' if elig['eligible'] else 'EXECUTION_VALIDATION_FAILED',{'execution_id':execution_id,'reasons':elig['reasons']}); return {'pass':elig['eligible'],'reasons':elig['reasons'],'status':e['status']}
    def prepare(self,execution_id,h):
        elig=self.execution_eligibility(h); e=self.store.get(execution_id)
        e['status']='READY' if elig['eligible'] else 'BLOCKED'; e['preflight']=elig; self.store.replace(execution_id,e); self.store.append_event('EXECUTION_READY' if elig['eligible'] else 'EXECUTION_VALIDATION_FAILED',{'execution_id':execution_id}); return e
    def execute(self,execution_id,h,actor=''):
        elig=self.execution_eligibility(h); e=self.store.get(execution_id)
        request_base={'execution_id':execution_id,'proposal_id':e['proposal_id'],'approval_id':e['approval_id'],'provider':e['provider'],'target_type':e['target_type'],'target_id':e['target_id'],'payload_hash':e['payload_hash'],'change_set':e['change_set']}
        rf=self._hash(request_base); existing=[a for a in self.store.attempts_for(execution_id) if a.get('request_fingerprint')==rf]
        if existing:
            out=dict(existing[-1]); out['duplicate_prevented']=True; return out
        if not elig['eligible']:
            e['status']='BLOCKED'; self.store.replace(execution_id,e); self.store.append_event('EXECUTION_VALIDATION_FAILED',{'execution_id':execution_id,'reasons':elig['reasons']})
            return {'attempt_id':self._uuid('attempt',request_base),'execution_id':execution_id,'attempt_no':len(self.store.attempts_for(execution_id))+1,'provider':e['provider'],'request_fingerprint':rf,'started_at':self._now(),'ended_at':self._now(),'transport_status':'NOT_SENT','provider_status':'NOT_MUTATED','provider_object_id':None,'receipt_id':None,'response_fingerprint':None,'error_class':'BLOCKED','retry_eligible':False,'reconciliation_required':False,'duplicate_prevented':False}
        e['status']='EXECUTING'; e['executed_by']=actor; e['started_at']=self._now(); self.store.replace(execution_id,e); self.store.append_event('EXECUTION_STARTED',{'execution_id':execution_id,'actor':actor})
        # MVP transport adapter is deliberately simulated/no-network. Existing Phase 6 provider transport remains the only future external mutation authority.
        rec={'attempt_id':self._uuid('attempt',request_base),'execution_id':execution_id,'attempt_no':len(self.store.attempts_for(execution_id))+1,'provider':e['provider'],'request_fingerprint':rf,'started_at':self._now(),'ended_at':self._now(),'transport_status':'SIMULATED_SUBMITTED','provider_status':'SUBMITTED','provider_object_id':None,'receipt_id':None,'response_fingerprint':self._hash({'submitted':True,'request':rf}),'error_class':None,'retry_eligible':False,'reconciliation_required':False,'duplicate_prevented':False}
        self.store.append_attempt(rec); e['status']='SUBMITTED'; self.store.replace(execution_id,e); self.store.append_event('EXECUTION_SUBMITTED',{'execution_id':execution_id,'request_fingerprint':rf}); return rec
    def retry_eligibility(self,x):
        unknown=self._norm(x.get('provider_status'))=='UNKNOWN' or self._norm(x.get('error_class'))=='TIMEOUT'
        eligible=self._norm(x.get('provider_status'))=='NO_MUTATION' and self._norm(x.get('error_class'))=='TRANSIENT' and x.get('approval_valid') is True and not unknown
        return {'eligible':eligible,'reconciliation_required':unknown,'blind_retry_allowed':False}
    def record_receipt(self,execution_id,r):
        e=self.store.get(execution_id); base={'execution_id':execution_id,'provider':e['provider'],'provider_object_id':r.get('provider_object_id'),'submitted_payload_hash':e['payload_hash'],'provider_response_hash':self._hash(r.get('provider_response') or {}),'delivery_state':self._norm(r.get('delivery_state') or 'UNKNOWN'),'processing_state':self._norm(r.get('processing_state') or 'UNKNOWN'),'visibility_state':self._norm(r.get('visibility_state') or 'UNKNOWN')}
        rec=dict(base,receipt_id=self._uuid('receipt',base),created_at=self._now(),verified_at=None); return self.store.append_receipt(rec)
    def verify(self,execution_id,readback):
        e=self.store.get(execution_id); self.store.append_event('EXECUTION_VERIFICATION_STARTED',{'execution_id':execution_id}); expected=e.get('expected_post_state') or {}; receipt=self.store.latest_receipt(execution_id)
        verified=bool(receipt) and all(readback.get(k)==v for k,v in expected.items())
        status='SUCCEEDED' if verified else 'UNKNOWN'; result={'execution_id':execution_id,'verified':verified,'status':status,'expected':expected,'readback':dict(readback),'technical_success':True if verified else None,'business_success':None,'verified_at':self._now()}
        self.store.append_verification(execution_id,result); e['status']=status; e['completed_at']=self._now() if verified else None; self.store.replace(execution_id,e); self.store.append_event('EXECUTION_SUCCEEDED' if verified else 'EXECUTION_UNKNOWN',{'execution_id':execution_id});
        if verified: self.measurement_handoff(execution_id)
        return result
    def measurement_handoff(self,execution_id):
        e=self.store.get(execution_id); s=e.get('success_criteria') or {}; v=self.store.latest_verification(execution_id) or {}
        rec={'execution_id':execution_id,'proposal_id':e['proposal_id'],'measurement_window':s.get('observation_window'),'primary_metric':s.get('primary_metric'),'baseline':s.get('baseline_value'),'success_threshold':s.get('success_threshold'),'failure_threshold':s.get('failure_threshold'),'technical_success':v.get('technical_success'),'business_success':None}
        self.store.append_measurement_handoff(rec); self.store.append_event('MEASUREMENT_HANDOFF_CREATED',{'execution_id':execution_id}); return rec
    def rollback_trigger_binding(self,h): return {'bound_to_phase7_9':bool((h.get('rollback_plan') or {}).get('rollback_trigger')),'rollback_plan':dict(h.get('rollback_plan') or {})}
    def rollback_eligibility(self,execution_id,authorization_ref=None):
        e=self.store.get(execution_id); reasons=[]
        if not e: reasons.append('EXECUTION_NOT_FOUND')
        elif e.get('status') not in ('SUCCEEDED','ROLLBACK_REQUIRED','ROLLBACK_PENDING'): reasons.append('ORIGINAL_EXECUTION_NOT_VERIFIED')
        if not authorization_ref: reasons.append('ROLLBACK_AUTHORIZATION_REQUIRED')
        if e and not e.get('rollback_plan'): reasons.append('MISSING_ROLLBACK_PLAN')
        return {'eligible':not reasons,'reasons':reasons}
    def request_rollback(self,execution_id,authorization_ref=None):
        e=self.store.get(execution_id); elig=self.rollback_eligibility(execution_id,authorization_ref); e['status']='ROLLBACK_REQUIRED' if elig['eligible'] else 'BLOCKED'; self.store.replace(execution_id,e); self.store.append_event('ROLLBACK_REQUESTED' if elig['eligible'] else 'ROLLBACK_FAILED',{'execution_id':execution_id}); return {'execution_id':execution_id,'status':e['status'],'eligible':elig['eligible']}
    def rollback(self,execution_id,authorization_ref=None):
        elig=self.rollback_eligibility(execution_id,authorization_ref); e=self.store.get(execution_id)
        if not elig['eligible'] and e.get('status')!='ROLLBACK_REQUIRED': return {'rollback_execution_id':None,'original_execution_id':execution_id,'rollback_target':None,'rollback_change_set':None,'authorization_ref':authorization_ref,'pre_rollback_state':None,'expected_restored_state':None,'status':'BLOCKED','receipt_id':None,'verification':None}
        rbp=e.get('rollback_plan') or {}; rec={'rollback_execution_id':self._uuid('rollback',{'execution_id':execution_id,'authorization_ref':authorization_ref,'target':rbp.get('rollback_target')}),'original_execution_id':execution_id,'rollback_target':rbp.get('rollback_target'),'rollback_change_set':{'restore':dict(e.get('pre_execution_state') or {})},'authorization_ref':authorization_ref,'pre_rollback_state':dict(e.get('expected_post_state') or {}),'expected_restored_state':dict(e.get('pre_execution_state') or {}),'status':'ROLLBACK_PENDING','receipt_id':None,'verification':None}
        self.store.append_rollback(rec); e['status']='ROLLBACK_PENDING'; self.store.replace(execution_id,e); self.store.append_event('ROLLBACK_STARTED',{'execution_id':execution_id}); return rec
    def verify_rollback(self,execution_id,readback):
        e=self.store.get(execution_id); rb=self.store.latest_rollback(execution_id); expected=(rb or {}).get('expected_restored_state') or {}; good=bool(rb) and all(readback.get(k)==v for k,v in expected.items()); status='ROLLED_BACK' if good else 'ROLLBACK_UNKNOWN'; rb=dict(rb or {}); rb['status']=status; rb['verification']={'verified':good,'readback':dict(readback),'verified_at':self._now()};
        if rb.get('rollback_execution_id'): self.store.append_rollback(rb)
        e['status']=status if status in EXECUTION_STATUSES else 'UNKNOWN'; self.store.replace(execution_id,e); self.store.append_event('ROLLBACK_SUCCEEDED' if good else 'ROLLBACK_UNKNOWN',{'execution_id':execution_id}); return {'execution_id':execution_id,'status':status,'verified':good}
    def reconcile(self,execution_id,state):
        e=self.store.get(execution_id); e['reconciliation_state']=self._norm(state.get('reconciliation_state') or 'UNKNOWN'); self.store.replace(execution_id,e); self.store.append_event('EXECUTION_RECONCILED',{'execution_id':execution_id,'state':e['reconciliation_state']}); return e
    def cancel(self,execution_id):
        e=self.store.get(execution_id)
        if e.get('status') in ('PREPARED','VALIDATING','READY'): e['status']='CANCELLED'
        self.store.replace(execution_id,e); return e
    def execution_conflict(self,a,b): return all(a.get(k)==b.get(k) for k in ('provider','target_type','target_id'))
    def phase7_11_handoff(self,execution_id):
        e=self.store.get(execution_id); return {'proposal_id':e['proposal_id'],'approval_id':e['approval_id'],'execution_id':execution_id,'receipt':self.store.latest_receipt(execution_id),'verification':self.store.latest_verification(execution_id),'rollback':self.store.latest_rollback(execution_id),'measurement_handoff':self.store.measurement_handoff(execution_id),'lineage_complete':True}
