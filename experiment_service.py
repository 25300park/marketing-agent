import json, hashlib, uuid, copy
from src.foundations.experiment_contracts import VERSION, RESULT_STATES, SECRET_PII_FIELDS

class ExperimentService:
    def __init__(self,store): self.store=store
    def _latest(self,eid):
        xs=[x for x in self.store.experiments() if x['experiment_id']==eid]
        return xs[-1] if xs else None
    def secret_pii_safe(self,v):
        t=json.dumps(v,sort_keys=True).lower(); return not any(k in t for k in SECRET_PII_FIELDS)
    def authority_summary(self):
        return {'publishing_authority':False,'provider_activation_authority':False,'optimization_authority':False,'budget_mutation_authority':False}
    def create_experiment(self,d,variants):
        if not self.secret_pii_safe({'d':d,'v':variants}): return {'result':'BLOCKED','reason':'SECRET_PII_UNSAFE'}
        if any(x['campaign_id']==d.get('campaign_id') and x.get('status') not in ('COMPLETED','STOPPED','INVALIDATED') for x in self.store.experiments()):
            self.store.append_event(d['experiment_id'],'OVERLAPPING_EXPERIMENT_BLOCKED',{}); return {'result':'BLOCKED','reason':'OVERLAPPING_EXPERIMENT'}
        if sum(v.get('role')=='CONTROL' for v in variants)!=1 or not any(v.get('role')=='TREATMENT' for v in variants): return {'result':'BLOCKED','reason':'CONTROL_REQUIRED'}
        if sum(float(v.get('allocation_weight',0)) for v in variants)!=100: return {'result':'BLOCKED','reason':'ALLOCATION_INVALID'}
        if len({v.get('provider') for v in variants})!=1: return {'result':'BLOCKED','reason':'PROVIDER_SCOPE_INVALID'}
        if any(len(v.get('changed_fields') or [])>1 for v in variants): return {'result':'BLOCKED','reason':'MULTI_VARIABLE_CONFOUNDING'}
        e=copy.deepcopy(d); e['version']=VERSION; e.setdefault('status','PROPOSED'); e['approved_by']=None; e['requester']=e.get('created_by')
        self.store.append_experiment(e)
        for v in variants: self.store.append_variant(e['experiment_id'],copy.deepcopy(v))
        self.store.append_event(e['experiment_id'],'EXPERIMENT_CREATED',{}); self.store.append_event(e['experiment_id'],'EXPERIMENT_PROPOSED',{})
        return {'result':'PASS','experiment':copy.deepcopy(e),'variants':copy.deepcopy(variants)}
    def approve(self,eid,requester,approver):
        e=self._latest(eid)
        if not e or requester==approver: return {'result':'BLOCKED','reason':'SELF_APPROVAL_BLOCKED'}
        n=copy.deepcopy(e); n['status']='APPROVED'; n['approval_state']='APPROVED'; n['approved_by']=approver; n['requester']=requester
        self.store.append_experiment(n); self.store.append_event(eid,'EXPERIMENT_APPROVED',{'approver':approver}); return {'result':'PASS','experiment':n}
    def definition_locked(self,eid): return copy.deepcopy(self._latest(eid))
    def bind_executions(self,eid,bindings):
        vs={v['variant_id']:v for v in self.store.variants(eid)}
        for b in bindings:
            v=vs.get(b['variant_id'])
            if not v or any(b.get(k)!=v.get(k) for k in ('content_id','payload_hash','asset_hash','provider','target_id')): return {'result':'BLOCKED','reason':'EXPERIMENT_EXECUTION_BINDING_INVALID'}
        for b in bindings: self.store.append_binding(eid,copy.deepcopy(b)); self.store.append_event(eid,'VARIANT_BOUND',{'variant_id':b['variant_id']})
        return {'result':'PASS','bindings':copy.deepcopy(bindings)}
    def start(self,eid):
        e=self._latest(eid)
        if not e or e.get('approval_state')!='APPROVED': return {'result':'BLOCKED','reason':'APPROVAL_REQUIRED'}
        if len(self.store.bindings(eid))<2: return {'result':'BLOCKED','reason':'BINDING_REQUIRED'}
        n=copy.deepcopy(e); n['status']='RUNNING'; self.store.append_experiment(n); self.store.append_event(eid,'EXPERIMENT_STARTED',{}); return {'result':'PASS','experiment':n}
    def stop(self,eid,reason):
        e=self._latest(eid); n=copy.deepcopy(e); n['status']='STOPPED'; n['stop_reason']=reason; self.store.append_experiment(n); self.store.append_event(eid,'EXPERIMENT_STOPPED',{'reason':reason}); return {'result':'PASS','experiment':n}
    def emergency_stop(self,eid): return self.stop(eid,'EMERGENCY_STOP')
    def _fingerprint(self,eid,data,aq,elapsed,dq):
        s=json.dumps({'eid':eid,'data':data,'aq':aq,'elapsed':elapsed,'dq':dq},sort_keys=True,separators=(',',':')); return hashlib.sha256(s.encode()).hexdigest()
    def preview_evaluation(self,eid,data,attribution_quality,elapsed_hours,data_quality='COMPLETE'):
        e=self._latest(eid); vs=self.store.variants(eid); control=next(v for v in vs if v['role']=='CONTROL'); treats=[v for v in vs if v['role']=='TREATMENT']; treat=treats[0]
        fp=self._fingerprint(eid,data,attribution_quality,elapsed_hours,data_quality); metric=e['primary_metric']; cv=data.get(control['variant_id'],{}).get(metric); tv=data.get(treat['variant_id'],{}).get(metric)
        samples={k:v.get('sample_size',0) for k,v in data.items()}; state='INCONCLUSIVE'; reason=None; winner=None; rel=None
        if data_quality=='INVALID': state='INVALID'; reason='DATA_QUALITY_INVALID'
        elif attribution_quality.get('unknown_rate',0)>0.50: state='INCONCLUSIVE'; reason='ATTRIBUTION_QUALITY_INSUFFICIENT'
        elif elapsed_hours < e['minimum_observation_window_hours']: state='INCONCLUSIVE'; reason='OBSERVATION_WINDOW_INCOMPLETE'
        elif any(x<e['minimum_sample_size'] for x in samples.values()): state='INCONCLUSIVE'; reason='INSUFFICIENT_SAMPLE'
        else:
            guard_failed=False
            for gm,limit in (e.get('guardrails') or {}).items():
                c=data[control['variant_id']].get(gm); t=data[treat['variant_id']].get(gm)
                if c not in (None,0) and t is not None and ((t-c)/c)<limit: guard_failed=True
            if guard_failed: state='INCONCLUSIVE'; reason='GUARDRAIL_FAILED'
            elif cv is None or tv is None: state='INVALID'; reason='PRIMARY_METRIC_MISSING'
            else:
                rel=(tv-cv)/cv if cv else None
                if rel is None: state='INCONCLUSIVE'; reason='ZERO_CONTROL_BASELINE'
                elif rel>=e.get('minimum_lift',0): state='VARIANT_WINS'; winner=treat['variant_id']
                elif rel<=-e.get('minimum_lift',0): state='CONTROL_WINS'; winner=control['variant_id']
                else: state='NO_MEANINGFUL_DIFFERENCE'
        rid=str(uuid.uuid5(uuid.NAMESPACE_URL,fp))
        return {'experiment_result_id':rid,'experiment_id':eid,'fingerprint':fp,'primary_metric':metric,'control_value':cv,'variant_values':{v['variant_id']:data.get(v['variant_id'],{}).get(metric) for v in treats},'absolute_difference':None if cv is None or tv is None else tv-cv,'relative_difference':rel,'sample_sizes':samples,'data_quality':data_quality,'attribution_quality':copy.deepcopy(attribution_quality),'result_state':state,'reason':reason,'confidence':'MEDIUM' if state in ('VARIANT_WINS','CONTROL_WINS','NO_MEANINGFUL_DIFFERENCE') else 'LOW','winner_variant_id':winner,'winner_deployed':False,'upstream_outcome_mutated':False,'upstream_attribution_mutated':False,'evidence_refs':['phase7_1_outcome','phase7_2_attribution']}
    def evaluate(self,eid,data,attribution_quality,elapsed_hours,data_quality='COMPLETE'):
        r=self.preview_evaluation(eid,data,attribution_quality,elapsed_hours,data_quality); self.store.append_event(eid,'EVALUATION_STARTED',{})
        self.store.append_result(eid,r['fingerprint'],r)
        if r['reason']=='GUARDRAIL_FAILED': self.store.append_event(eid,'GUARDRAIL_FAILED',{})
        elif r['result_state']=='INCONCLUSIVE': self.store.append_event(eid,'EXPERIMENT_INCONCLUSIVE',{})
        elif r['result_state'] in ('VARIANT_WINS','CONTROL_WINS'): self.store.append_event(eid,'EXPERIMENT_WINNER_IDENTIFIED',{'winner':r['winner_variant_id']})
        elif r['result_state']=='INVALID': self.store.append_event(eid,'DATA_QUALITY_BLOCKED',{})
        self.store.append_event(eid,'EVALUATION_COMPLETED',{})
        existing=[x for x in self.store.results(eid) if x['fingerprint']==r['fingerprint']]; return copy.deepcopy(existing[0] if existing else r)
    def registry(self):
        latest={}
        for e in self.store.experiments(): latest[e['experiment_id']]=e
        return list(latest.values())
    def read_model(self,eid):
        rs=self.store.results(eid); return {'experiment':self._latest(eid),'variants':self.store.variants(eid),'bindings':self.store.bindings(eid),'result':rs[-1] if rs else None,'history':self.store.events(eid)}
    def phase7_4_handoff(self,eid):
        rm=self.read_model(eid); r=rm['result'] or {}
        return {'hypothesis':rm['experiment'].get('hypothesis'),'variants':rm['variants'],'primary_metric':rm['experiment'].get('primary_metric'),'result':r.get('result_state'),'confidence':r.get('confidence'),'sample_sizes':r.get('sample_sizes'),'data_quality':r.get('data_quality'),'attribution_quality':r.get('attribution_quality'),'evidence_refs':r.get('evidence_refs',[])}
