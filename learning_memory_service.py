import copy, json, hashlib, uuid
from datetime import datetime, timezone, timedelta
from src.foundations.learning_memory_contracts import VERSION, EVIDENCE_STRENGTHS, SECRET_PII_FIELDS

class LearningMemoryService:
    def __init__(self,store): self.store=store
    def authority_summary(self):
        return {'ai_can_summarize':True,'ai_can_validate':False,'ai_can_activate':False,'rule_engine_controls_status':True,'optimization_authority':False,'publishing_authority':False,'budget_authority':False}
    def secret_pii_safe(self,v):
        t=json.dumps(v,sort_keys=True).lower(); return not any(k in t for k in SECRET_PII_FIELDS)
    def _latest(self,lid):
        xs=self.store.learning_records(lid); return xs[-1] if xs else None
    def _scope_key(self,scope): return json.dumps(scope,sort_keys=True,separators=(',',':'))
    def same_context(self,a,b):
        keys=('provider','location','property_type','language','content_type')
        return all(a.get(k)==b.get(k) for k in keys if a.get(k) is not None and b.get(k) is not None)
    def assess_independence(self,evidence):
        seen=set(); independent=[]
        for e in evidence:
            k=(e.get('campaign_id'),e.get('experiment_id') or e.get('source_id'))
            # same campaign is not independent even if experiment differs
            k=('campaign',e.get('campaign_id')) if e.get('campaign_id') else k
            if k in seen: continue
            seen.add(k); independent.append(e)
        return {'independent_count':len(independent),'independent_evidence':copy.deepcopy(independent)}
    def _eligible(self,e):
        if e.get('source_type')!='PHASE7_3_EXPERIMENT': return True
        return e.get('experiment_status')=='COMPLETED' and e.get('result_state') in ('VARIANT_WINS','CONTROL_WINS','NO_MEANINGFUL_DIFFERENCE') and e.get('valid') is True and e.get('minimum_sample_met') is True and e.get('observation_window_met') is True and e.get('data_quality') not in ('INVALID','DEGRADED')
    def _direction(self,evidence):
        dirs={e.get('direction','UNKNOWN') for e in evidence}
        return next(iter(dirs)) if len(dirs)==1 else 'MIXED'
    def _strength(self,evidence):
        if all(e.get('source_type')=='PHASE7_3_EXPERIMENT' for e in evidence): return 'EXPERIMENTAL'
        vals=[e.get('evidence_strength','WEAK_OBSERVATIONAL') for e in evidence]
        order={x:i for i,x in enumerate(('WEAK_OBSERVATIONAL','MODERATE_OBSERVATIONAL','STRONG_OBSERVATIONAL','EXPERIMENTAL'))}
        return max(vals,key=lambda x:order.get(x,0))
    def _confidence(self,strength,n):
        if n>=3 and strength=='EXPERIMENTAL': return 'HIGH'
        if n>=2 and strength in ('EXPERIMENTAL','STRONG_OBSERVATIONAL'): return 'MEDIUM'
        if n>=1: return 'LOW'
        return 'INSUFFICIENT'
    def _fingerprint(self,evidence,pattern_type,scope):
        src=sorted(str(e.get('source_id')) for e in evidence)
        f={'pattern_type':pattern_type,'scope':scope,'feature':[(e.get('feature_name'),e.get('feature_value')) for e in evidence],'metric':sorted({e.get('metric') for e in evidence}),'sources':src}
        return hashlib.sha256(json.dumps(f,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    def preview_candidate(self,evidence,pattern_type,scope):
        if not evidence: return {'result':'BLOCKED','reason':'MISSING_EVIDENCE'}
        if not self.secret_pii_safe({'evidence':evidence,'scope':scope}): return {'result':'BLOCKED','reason':'SECRET_PII_UNSAFE'}
        if scope.get('scope_type')=='GLOBAL' and any(any(e.get(k) for k in ('provider','location','property_type','language')) for e in evidence): return {'result':'BLOCKED','reason':'LOCAL_TO_GLOBAL_SCOPE_BLOCKED'}
        if any(not self._eligible(e) for e in evidence): return {'result':'BLOCKED','reason':'EXPERIMENT_NOT_LEARNING_ELIGIBLE'}
        indep=self.assess_independence(evidence); n=indep['independent_count']; strength=self._strength(evidence); direction=self._direction(evidence); metric=evidence[0].get('metric'); effect=sum(float(e.get('observed_effect') or 0) for e in evidence)/len(evidence)
        fp=self._fingerprint(evidence,pattern_type,scope); lid=str(uuid.uuid5(uuid.NAMESPACE_URL,fp)); times=[datetime.fromisoformat(e['occurred_at']) for e in evidence if e.get('occurred_at')]; now=max(times) if times else datetime(1970,1,1,tzinfo=timezone.utc); expiry=now+timedelta(days=90)
        statement=f"Within scope {self._scope_key(scope)}, {evidence[0].get('feature_name')}={evidence[0].get('feature_value')} showed {direction.lower()} effect on {metric} ({effect:+.4f})."
        learning={'learning_id':lid,'version':VERSION,'fingerprint':fp,'pattern_type':pattern_type,'scope_type':scope.get('scope_type','SCOPED'),'scope':copy.deepcopy(scope),'scope_key':self._scope_key(scope),'statement':statement,'direction':direction,'metric':metric,'observed_effect':effect,'sample_size':sum(int(e.get('sample_size') or 0) for e in evidence),'evidence_window':{'start':min(e.get('occurred_at','') for e in evidence),'end':max(e.get('occurred_at','') for e in evidence)},'confidence':self._confidence(strength,n),'evidence_quality':'VALID' if n else 'INSUFFICIENT','evidence_strength':strength,'source_type':'CROSS_EVIDENCE' if len({e.get('source_type') for e in evidence})>1 else evidence[0].get('source_type'),'source_ids':sorted(str(e.get('source_id')) for e in evidence),'evidence_refs':sum((list(e.get('evidence_refs') or []) for e in evidence),[]),'status':'CANDIDATE','feature_name':evidence[0].get('feature_name'),'feature_value':evidence[0].get('feature_value'),'supporting_evidence_count':len([e for e in evidence if e.get('direction')==direction]),'contradicting_evidence_count':0,'causation_claimed':strength=='EXPERIMENTAL','created_at':now.isoformat(),'validated_at':None,'expires_at':expiry.isoformat(),'superseded_by':None}
        return {'result':'PASS','learning':learning,'evidence':copy.deepcopy(evidence)}
    def extract_candidate(self,evidence,pattern_type,scope):
        p=self.preview_candidate(evidence,pattern_type,scope)
        if p['result']!='PASS': return p
        old=self.store.find_fingerprint(p['learning']['fingerprint'])
        if old: return {'result':'PASS','learning':old,'deduplicated':True}
        lid=p['learning']['learning_id']; self.store.append_event(lid,'LEARNING_EXTRACTION_STARTED',{})
        self.store.append_learning(p['learning'])
        for e in p['evidence']:
            x=copy.deepcopy(e); x['upstream_mutated']=False; self.store.append_evidence(lid,x)
        self.store.append_event(lid,'LEARNING_CANDIDATE_CREATED',{})
        return {'result':'PASS','learning':copy.deepcopy(p['learning']),'deduplicated':False}
    def validate(self,lid,actor):
        l=self._latest(lid)
        if not l: return {'result':'BLOCKED','reason':'LEARNING_NOT_FOUND'}
        ev=self.store.evidence(lid); ind=self.assess_independence(ev)
        if ind['independent_count']<2 or l.get('evidence_quality')!='VALID' or l.get('direction') in ('MIXED','UNKNOWN'): return {'result':'BLOCKED','reason':'VALIDATION_GATE_FAILED'}
        n=copy.deepcopy(l); n['status']='VALIDATED'; n['validated_at']=datetime.now(timezone.utc).isoformat(); n['confidence']=self._confidence(n['evidence_strength'],ind['independent_count']); n['validated_by']=actor
        self.store.append_learning(n); self.store.append_event(lid,'LEARNING_VALIDATED',{'actor':actor}); return {'result':'PASS','learning':n}
    def reject(self,lid,actor,reason='REJECTED'):
        l=self._latest(lid); n=copy.deepcopy(l); n['status']='REJECTED'; n['rejected_by']=actor; n['reject_reason']=reason; self.store.append_learning(n); self.store.append_event(lid,'LEARNING_REJECTED',{'actor':actor}); return {'result':'PASS','learning':n}
    def freshness(self,l,now=None):
        now=now or datetime.now(timezone.utc); created=datetime.fromisoformat(l['created_at']); expiry=datetime.fromisoformat(l['expires_at']); age=(now-created).days
        if now>=expiry: return 'EXPIRED'
        if age>=60: return 'STALE'
        if age>=30: return 'AGING'
        return 'FRESH'
    def revalidate(self,lid,new_evidence,actor):
        l=self._latest(lid)
        if not l: return {'result':'BLOCKED','reason':'LEARNING_NOT_FOUND'}
        self.store.append_event(lid,'LEARNING_REVALIDATION_STARTED',{'actor':actor})
        contradictory=[e for e in new_evidence if self.same_context(e,{**e,**l.get('scope',{})}) and e.get('direction') not in (l.get('direction'),'NEUTRAL')]
        n=copy.deepcopy(l); state='CONFIRMED'
        if contradictory:
            n['status']='CONFLICTED'; n['contradicting_evidence_count']=n.get('contradicting_evidence_count',0)+len(contradictory); state='CONFLICTED'
            for e in contradictory:
                x=copy.deepcopy(e); x['upstream_mutated']=False; self.store.append_evidence(lid,x); self.store.append_conflict(lid,{'learning_id':lid,'source_id':e.get('source_id'),'direction':e.get('direction')})
            self.store.append_event(lid,'LEARNING_CONFLICT_DETECTED',{'count':len(contradictory)})
        else:
            n['status']='VALIDATED'; n['supporting_evidence_count']=n.get('supporting_evidence_count',0)+len(new_evidence); state='STRENGTHENED' if new_evidence else 'CONFIRMED'; self.store.append_event(lid,'LEARNING_STRENGTHENED' if new_evidence else 'LEARNING_CONFIRMED',{})
        self.store.append_learning(n); rv={'learning_id':lid,'state':state,'actor':actor,'source_ids':[e.get('source_id') for e in new_evidence]}; self.store.append_revalidation(lid,rv)
        return {'result':'PASS','learning':n,'revalidation_state':state}
    def read_model(self,lid):
        l=self._latest(lid); ev=self.store.evidence(lid); direction=l.get('direction') if l else None
        return {'learning':l,'supporting_evidence':[e for e in ev if e.get('direction')==direction],'contradicting_evidence':[e for e in ev if direction and e.get('direction') not in (direction,'NEUTRAL')],'conflicts':self.store.conflicts(lid),'history':self.store.events(lid),'revalidations':self.store.revalidations(lid)}
    def phase7_5_handoff(self):
        latest={}
        for l in self.store.learning_records(): latest[l['learning_id']]=l
        vals=[l for l in latest.values() if l.get('status') in ('VALIDATED','ACTIVE')]
        return {'validated_learning':copy.deepcopy(vals),'scope':[l.get('scope') for l in vals],'direction':[l.get('direction') for l in vals],'effect':[l.get('observed_effect') for l in vals],'confidence':[l.get('confidence') for l in vals],'freshness':[self.freshness(l) for l in vals],'supporting_evidence':sum((self.read_model(l['learning_id'])['supporting_evidence'] for l in vals),[]),'conflicts':sum((self.store.conflicts(l['learning_id']) for l in vals),[])}
