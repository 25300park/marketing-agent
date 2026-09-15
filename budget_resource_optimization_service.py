import hashlib, json, uuid
from src.foundations.budget_resource_optimization_contracts import *

class BudgetResourceOptimizationService:
    version=VERSION
    POLICY_VERSION='BRO_POLICY/v1'
    MIN_SAMPLE=20
    MAX_UNKNOWN_ATTRIBUTION=0.50

    def __init__(self,store): self.store=store
    def _stable(self,obj): return json.dumps(obj,sort_keys=True,separators=(',',':'),default=str)
    def _hash(self,obj): return hashlib.sha256(self._stable(obj).encode()).hexdigest()
    def _uuid(self,kind,obj): return str(uuid.uuid5(uuid.NAMESPACE_URL,f'{VERSION}:{kind}:{self._hash(obj)}'))
    def _norm(self,x): return str(x or '').strip().upper().replace('-','_').replace(' ','_')
    def safe_div(self,n,d):
        if n is None or d in (None,0): return None
        return round(float(n)/float(d),2)
    def secret_pii_safe(self,payload): return not any(str(k).lower() in PII_SECRET_FIELDS for k in (payload or {}).keys())
    def currency_comparable(self,a,b): return bool(a.get('currency')) and self._norm(a.get('currency'))==self._norm(b.get('currency'))
    def attribution_quality(self,x):
        r=float(x.get('attribution_unknown_rate',1.0) or 0)
        return 'INSUFFICIENT' if r>self.MAX_UNKNOWN_ATTRIBUTION else ('HIGH' if r<=0.1 else 'MEDIUM')
    def freshness(self,x):
        v=self._norm(x.get('freshness') or 'FRESH'); return v if v in FRESHNESS_STATES else 'FRESH'
    def quality_adjusted_efficiency(self,x):
        spend=float(x.get('spend') or 0)
        return {
            'cpm': self.safe_div(spend*1000,x.get('impressions')),
            'cpc': self.safe_div(spend,x.get('clicks')),
            'cpl': self.safe_div(spend,x.get('leads')),
            'cpql': self.safe_div(spend,x.get('qualified_leads')),
            'cost_per_viewing': self.safe_div(spend,x.get('viewings')),
            'cost_per_contract': self.safe_div(spend,x.get('contracts')),
            'cost_per_transaction': self.safe_div(spend,x.get('transactions')),
            'roas': self.safe_div(x.get('revenue'),spend),
        }
    def best_efficiency_metric(self,x):
        for metric,count in [('cost_per_transaction',x.get('transactions')),('cost_per_contract',x.get('contracts')),('cost_per_viewing',x.get('viewings')),('cpql',x.get('qualified_leads')),('cpl',x.get('leads')),('cpc',x.get('clicks'))]:
            if count not in (None,0): return metric
        return 'cpm' if x.get('impressions') else 'UNKNOWN'
    def evaluate(self,x):
        self.store.append_event('BUDGET_RESOURCE_EVALUATION_STARTED',{'provider':self._norm(x.get('provider'))})
        eff=self.quality_adjusted_efficiency(x)
        contamination=self._norm(x.get('provider_health')) not in ('READY','HEALTHY','PASS','OK','') or self._norm(x.get('delivery_state')) in ('FAILED','UNKNOWN','RECONCILIATION_REQUIRED')
        rec={
            'cost_evidence_id':self._uuid('cost',{'provider':x.get('provider'),'campaign_id':x.get('campaign_id'),'window':x.get('observation_window'),'evidence':x.get('evidence_refs')}),
            'provider':self._norm(x.get('provider')),'campaign_id':x.get('campaign_id'),'content_id':x.get('content_id'),'objective':self._norm(x.get('objective')),
            'currency':self._norm(x.get('currency')),'spend':x.get('spend'),'impressions':x.get('impressions'),'clicks':x.get('clicks'),'leads':x.get('leads'),
            'qualified_leads':x.get('qualified_leads'),'viewings':x.get('viewings'),'contracts':x.get('contracts'),'transactions':x.get('transactions'),'revenue':x.get('revenue'),
            **eff,'observation_window':x.get('observation_window'),'data_quality':self._norm(x.get('data_quality')),'attribution_quality':self.attribution_quality(x),
            'freshness':self.freshness(x),'operational_contamination':contamination,'evidence_refs':list(x.get('evidence_refs') or []),'accounting_final_expense':False
        }
        self.store.append_efficiency(rec)
        self.store.append_event('OPERATIONAL_CONTAMINATION_DETECTED' if contamination else 'BUDGET_RESOURCE_EVALUATION_COMPLETED',{'cost_evidence_id':rec['cost_evidence_id']})
        if rec['attribution_quality']=='INSUFFICIENT': self.store.append_event('ATTRIBUTION_INSUFFICIENT',{'cost_evidence_id':rec['cost_evidence_id']})
        return rec
    def optimization_record(self,x):
        eff=self.quality_adjusted_efficiency(x); metric=self.best_efficiency_metric(x)
        obj={'resource_type':'PAID_MEDIA_BUDGET','objective':self._norm(x.get('objective')),'provider':self._norm(x.get('provider')),'campaign_id':x.get('campaign_id'),'evidence':x.get('evidence_refs')}
        rec={'resource_optimization_id':self._uuid('resource',obj),'resource_type':'PAID_MEDIA_BUDGET','objective':obj['objective'],'scope':dict(x.get('scope') or {}),'provider':obj['provider'],'campaign_id':x.get('campaign_id'),'content_id':x.get('content_id'),'current_allocation':x.get('current_allocation'),'baseline_allocation':x.get('baseline_allocation'),'efficiency_metric':metric,'current_efficiency':eff.get(metric),'baseline_efficiency':x.get('baseline_efficiency'),'confidence':'LOW' if self.attribution_quality(x)=='INSUFFICIENT' else 'HIGH','evidence_quality':self._norm(x.get('data_quality')),'freshness':self.freshness(x),'risk_level':self.risk_level(x),'experiment_required':True,'supporting_evidence':list(x.get('evidence_refs') or []),'contradicting_evidence':[],'priority_score':self.opportunity_score(x),'status':'DETECTED'}
        self.store.append_resource(rec); return rec
    def marginal_efficiency(self,bands):
        b=sorted(bands,key=lambda v:float(v.get('spend') or 0)); out=[]
        for a,c in zip(b,b[1:]):
            ds=float(c.get('spend') or 0)-float(a.get('spend') or 0); do=float(c.get('outcome') or 0)-float(a.get('outcome') or 0)
            out.append({'from_spend':a.get('spend'),'to_spend':c.get('spend'),'marginal_efficiency':round(do/ds,8) if ds>0 else None})
        return out
    def detect_diminishing_returns(self,bands):
        if len(bands)<3: return {'signal_type':'INSUFFICIENT_EVIDENCE','reason':'MIN_THREE_COMPARABLE_SPEND_BANDS'}
        m=self.marginal_efficiency(bands); vals=[v['marginal_efficiency'] for v in m if v['marginal_efficiency'] is not None]
        signal='DIMINISHING_RETURNS' if len(vals)>=2 and vals[-1]<vals[0]*0.75 else 'HIGH_EFFICIENCY'
        return {'signal_type':signal,'marginal':m,'causal_claim':False}
    def concentration_risk(self,allocations,provider_health=None,alternatives=0):
        mx=max((float(v or 0) for v in allocations.values()),default=0); provider=max(allocations,key=lambda k:allocations[k]) if allocations else None
        return {'signal_type':'OVERCONCENTRATION_RISK' if mx>=0.75 else 'INSUFFICIENT_EVIDENCE','provider':provider,'max_share':mx,'provider_health':dict(provider_health or {}),'alternatives_considered':int(alternatives or 0),'automatic_reallocation':False}
    def underutilized_opportunity(self,x):
        enough=int(x.get('sample_size') or 0)>=self.MIN_SAMPLE and self.attribution_quality(x)!='INSUFFICIENT'
        eff=self.quality_adjusted_efficiency(x); qual=float((x.get('quality') or {}).get('qualification_rate') or 0)
        signal='UNDERUTILIZED_OPPORTUNITY' if enough and float(x.get('current_allocation') or 0)<=0.15 and qual>=0.20 and eff.get('cpql') is not None else 'INSUFFICIENT_EVIDENCE'
        return {'signal_type':signal,'candidate_direction':'TEST_MORE' if signal=='UNDERUTILIZED_OPPORTUNITY' else 'NO_ACTION','execution_authority':False}
    def low_efficiency_signal(self,x):
        enough=int(x.get('sample_size') or 0)>=self.MIN_SAMPLE and self.attribution_quality(x)!='INSUFFICIENT'
        cpql=self.quality_adjusted_efficiency(x).get('cpql'); signal='LOW_EFFICIENCY' if enough and cpql is not None and cpql>1000 else 'INSUFFICIENT_EVIDENCE'
        return {'signal_type':signal,'pause_authority':False,'candidate_direction':'TEST_LESS' if signal=='LOW_EFFICIENCY' else 'NO_ACTION'}
    def experiment_evidence(self,e):
        metric=self._norm(e.get('primary_metric')); return {'eligible':bool(e.get('experiment_valid')) and self._norm(e.get('experiment_status'))=='COMPLETED' and metric in QUALITY_EXPERIMENT_METRICS,'metric':metric,'budget_causality_proven':False}
    def causality_summary(self): return {'spend_causes_outcome':False,'historical_correlation_is_causation':False,'budget_causal_claim_allowed_without_budget_experiment':False}
    def content_context(self,c): return {'content_quality_score':c.get('content_quality_score'),'qualified_lead_rate':c.get('qualified_lead_rate'),'quality_adjusted':c.get('qualified_lead_rate') is not None,'auto_preference':False}
    def resource_capacity(self,r):
        cap=float(r.get('capacity') or 0); demand=float(r.get('demand') or 0); return {'resource_type':r.get('resource_type'),'demand':demand,'capacity':cap,'utilization':round(demand/cap,4) if cap else None}
    def resource_constraint(self,r):
        s=self.resource_capacity(r); s['signal_type']='RESOURCE_CONSTRAINT' if s['utilization'] is not None and s['utilization']>1 else 'INSUFFICIENT_EVIDENCE'; s['staff_assignment_authority']=False; return s
    def opportunity_score(self,x):
        q=x.get('quality') or {}; quality=float(q.get('qualification_rate') or 0)*25; sample=min(15,float(x.get('sample_size') or 0)/10); data={'HIGH':15,'MEDIUM':8,'LOW':3}.get(self._norm(x.get('data_quality')),0); attr={'HIGH':15,'MEDIUM':7}.get(self.attribution_quality(x),0); fresh={'FRESH':10,'AGING':5}.get(self.freshness(x),0); impact=min(20,float(x.get('transactions') or 0)*4+float(x.get('contracts') or 0)); risk=20 if self._norm(x.get('provider_health')) not in ('READY','HEALTHY','PASS','OK','') else 0
        return round(max(0,min(100,quality+sample+data+attr+fresh+impact-risk)),2)
    def risk_level(self,x):
        score=0
        if float(x.get('attribution_unknown_rate',0) or 0)>0.5: score+=2
        if self._norm(x.get('provider_health')) not in ('READY','HEALTHY','PASS','OK',''): score+=2
        if self.freshness(x) in ('STALE','EXPIRED'): score+=1
        if score>=4:return 'CRITICAL'
        if score>=3:return 'HIGH'
        if score>=1:return 'MEDIUM'
        return 'LOW'
    def guardrail_summary(self,g):
        return {'max_change_pct':g.get('max_change_pct'),'daily_spend_ceiling':g.get('daily_spend_ceiling'),'campaign_spend_ceiling':g.get('campaign_spend_ceiling'),'provider_spend_ceiling':g.get('provider_spend_ceiling'),'rollback_threshold':g.get('rollback_threshold'),'policy_version':g.get('policy_version'),'ai_can_author_guardrails':False}
    def candidate_from(self,x):
        under=self.underutilized_opportunity(x); low=self.low_efficiency_signal(x)
        direction='TEST_MORE' if under['signal_type']=='UNDERUTILIZED_OPPORTUNITY' else ('TEST_LESS' if low['signal_type']=='LOW_EFFICIENCY' else 'INVESTIGATE')
        status='BLOCKED' if self.attribution_quality(x)=='INSUFFICIENT' or self._norm(x.get('provider_health')) not in ('READY','HEALTHY','PASS','OK','') else 'EXPERIMENT_REQUIRED'
        base={'candidate_type':'EXPANSION_TEST' if direction=='TEST_MORE' else ('REDUCTION_TEST' if direction=='TEST_LESS' else 'INVESTIGATE'),'resource_type':'PAID_MEDIA_BUDGET','scope':dict(x.get('scope') or {}),'objective':self._norm(x.get('objective')),'direction':direction,'evidence_set':sorted(x.get('evidence_refs') or []),'policy_version':self.POLICY_VERSION}
        fingerprint=self._hash(base)
        return {'budget_candidate_id':self._uuid('candidate',base),'fingerprint':fingerprint,'candidate_type':base['candidate_type'],'resource_type':'PAID_MEDIA_BUDGET','scope':base['scope'],'objective':base['objective'],'current_state':{'allocation':x.get('current_allocation')},'candidate_direction':direction,'estimated_gain':None,'estimated_risk':self.risk_level(x),'confidence':'LOW' if status=='BLOCKED' else 'MEDIUM','priority_score':self.opportunity_score(x),'experiment_required':True,'guardrail_refs':[self._hash(x.get('guardrails') or {})] if x.get('guardrails') else [],'evidence_refs':base['evidence_set'],'status':status,'freshness':self.freshness(x),'created_at_basis':x.get('observation_window')}
    def store_candidate(self,rec):
        out=self.store.append_candidate(rec)
        for ev in rec.get('evidence_refs') or []: self.store.append_evidence(rec['budget_candidate_id'],{'evidence_ref':ev})
        self.store.append_event('OPTIMIZATION_CANDIDATE_CREATED',{'budget_candidate_id':rec['budget_candidate_id']})
        return out
    def simulate(self,candidate,hypothetical_change_pct):
        bounded=max(-0.25,min(0.25,float(hypothetical_change_pct or 0)))
        base={'candidate_id':candidate.get('budget_candidate_id'),'change_pct':bounded,'evidence':candidate.get('evidence_refs'),'guardrails':candidate.get('guardrail_refs')}
        rec={'simulation_id':self._uuid('simulation',base),'candidate_id':candidate.get('budget_candidate_id'),'baseline_allocation':candidate.get('current_state',{}).get('allocation'),'hypothetical_change_pct':bounded,'assumption_set':['HISTORICAL_RANGE_ONLY','NO_CAUSAL_GUARANTEE'],'estimated_outcome_range':None,'estimated_efficiency_range':None,'confidence':'LOW','risk':candidate.get('estimated_risk'),'evidence_refs':candidate.get('evidence_refs'),'external_provider_called':False,'projection_is_guarantee':False}
        self.store.append_simulation(rec); self.store.append_event('BUDGET_SIMULATION_CREATED',{'simulation_id':rec['simulation_id']}); return rec
    def authority_summary(self): return {'budget_execution_authority':False,'campaign_mutation_authority':False,'accounting_authority':False,'staff_assignment_authority':False,'employee_performance_authority':False,'priority_is_execution_authority':False,'publishing_authority':False,'provider_activation_authority':False}
    def handoff(self): return {'optimization_candidate':True,'resource_type':True,'objective':True,'direction':True,'estimated_gain':True,'risk':True,'confidence':True,'priority':True,'experiment_required':True,'guardrail_refs':True,'evidence':True,'freshness':True,'direct_execution':False}
