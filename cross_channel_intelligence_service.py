import copy, hashlib, json, uuid
from datetime import datetime, timezone, timedelta
from src.foundations.cross_channel_intelligence_contracts import VERSION, SECRET_PII_FIELDS

class CrossChannelIntelligenceService:
    version=VERSION
    def __init__(self,store): self.store=store
    def authority_summary(self):
        return {'direct_action_authority':False,'priority_score_is_execution_authority':False,'optimization_authority':False,'budget_authority':False,'publishing_authority':False,'provider_activation_authority':False}
    def secret_pii_safe(self,v):
        t=json.dumps(v,sort_keys=True).lower(); return not any(k in t for k in SECRET_PII_FIELDS)
    def safe_rate(self,n,d):
        if n is None or d in (None,0): return None
        return float(n)/float(d)
    def metric_for_objective(self,obj):
        return {'REACH':'reach','ENGAGEMENT':'engagements','TRAFFIC':'clicks','LEAD_GENERATION':'leads','QUALIFIED_LEADS':'qualified_leads','VIEWINGS':'viewings','CONTRACTS':'contracts','TRANSACTIONS':'transactions','REVENUE':'revenue','COST_EFFICIENCY':'cost_per_qualified_lead'}.get(obj)
    def context_compatible(self,a,b):
        sa=a.get('scope',{}); sb=b.get('scope',{})
        for k in ('location','property_type','transaction_type','language','campaign_type','audience_segment'):
            if sa.get(k) is not None and sb.get(k) is not None and sa.get(k)!=sb.get(k): return False
        return True
    def _metric_value(self,e,obj):
        if obj=='COST_EFFICIENCY': return self.cost_efficiency(e).get('cost_per_qualified_lead')
        return e.get('metrics',{}).get(self.metric_for_objective(obj))
    def _scope(self,a,b=None):
        sa=copy.deepcopy(a.get('scope',{}))
        if b is None: return sa
        return {k:v for k,v in sa.items() if b.get('scope',{}).get(k)==v}
    def compare_channels(self,a,b,objective):
        base={'comparison_id':str(uuid.uuid5(uuid.NAMESPACE_URL,hashlib.sha256(json.dumps([a,b,objective],sort_keys=True).encode()).hexdigest())),'objective':objective,'provider_a':a.get('provider'),'provider_b':b.get('provider'),'metric':self.metric_for_objective(objective),'scope':self._scope(a,b)}
        if objective not in ('REACH','ENGAGEMENT','TRAFFIC','LEAD_GENERATION','QUALIFIED_LEADS','VIEWINGS','CONTRACTS','TRANSACTIONS','REVENUE','COST_EFFICIENCY'): return {**base,'comparable':False,'reason':'OBJECTIVE_INVALID'}
        if not self.context_compatible(a,b): return {**base,'comparable':False,'reason':'CONTEXT_MISMATCH'}
        if min(int(a.get('sample_size') or 0),int(b.get('sample_size') or 0))<10: return {**base,'comparable':False,'reason':'INSUFFICIENT_SAMPLE'}
        va=self._metric_value(a,objective); vb=self._metric_value(b,objective)
        if va is None or vb is None: return {**base,'comparable':False,'reason':'METRIC_UNAVAILABLE'}
        delta=float(va)-float(vb); rel=None if float(vb)==0 else delta/abs(float(vb))
        return {**base,'value_a':va,'value_b':vb,'absolute_delta':delta,'relative_delta':rel,'sample_a':a.get('sample_size'),'sample_b':b.get('sample_size'),'confidence':'HIGH' if self.evidence_quality(a)=='HIGH' and self.evidence_quality(b)=='HIGH' else 'MEDIUM','data_quality':'HIGH','freshness':'FRESH','comparable':True,'reason':'COMPARABLE'}
    def eligible_evidence(self,e):
        if e.get('provider_health') not in (None,'READY','PRODUCTION_ACTIVE','READY_FOR_LIVE'): return {'eligible':False,'reason':'OPERATIONAL_EVIDENCE_CONTAMINATED'}
        if float(e.get('attribution_unknown_rate') or 0)>0.5: return {'eligible':False,'reason':'INSUFFICIENT_EVIDENCE'}
        if e.get('data_quality') in ('INVALID','LOW','INSUFFICIENT'): return {'eligible':False,'reason':'INSUFFICIENT_EVIDENCE'}
        if int(e.get('sample_size') or 0)<10: return {'eligible':False,'reason':'INSUFFICIENT_EVIDENCE'}
        return {'eligible':True,'reason':'ELIGIBLE'}
    def evidence_quality(self,e):
        if self.eligible_evidence(e)['eligible'] is False: return 'INSUFFICIENT'
        if e.get('data_quality')=='HIGH' and float(e.get('attribution_unknown_rate') or 0)<=0.1 and int(e.get('sample_size') or 0)>=100: return 'HIGH'
        if int(e.get('sample_size') or 0)>=50: return 'MEDIUM'
        return 'LOW'
    def business_weight(self,obj): return {'VIEWS':1,'ENGAGEMENT':2,'CLICKS':3,'LEADS':4,'QUALIFIED_LEADS':5,'VIEWINGS':6,'CONTRACTS':7,'TRANSACTIONS':8}.get(obj,0)
    def lead_quality_signal(self,a,b):
        ra=self.safe_rate(a.get('metrics',{}).get('qualified_leads'),a.get('metrics',{}).get('leads')); rb=self.safe_rate(b.get('metrics',{}).get('qualified_leads'),b.get('metrics',{}).get('leads'))
        win=a if (ra or 0)>=(rb or 0) else b
        return {'signal_type':'LEAD_QUALITY_STRENGTH','provider':win.get('provider'),'qualified_lead_rate':max(ra or 0,rb or 0)}
    def cost_efficiency(self,e):
        m=e.get('metrics',{}); q=int(m.get('qualified_leads') or 0); c=float(m.get('cost') or 0); contracts=int(m.get('contracts') or 0)
        cpql=None if q==0 else c/q
        return {'provider':e.get('provider'),'cost_per_qualified_lead':cpql,'quality_adjusted':q>=10 and contracts>0,'signal_type':'COST_EFFICIENCY' if q>=10 and contracts>0 else 'COST_INEFFICIENCY'}
    def funnel_signals(self,e):
        m=e.get('metrics',{}); out=[]
        lq=self.safe_rate(m.get('qualified_leads'),m.get('leads'))
        if lq is not None and lq<0.1: out.append({'signal_type':'FUNNEL_WEAKNESS','provider':e.get('provider'),'stage':'LEAD_TO_QUALIFIED','value':lq})
        elif lq is not None: out.append({'signal_type':'FUNNEL_STRENGTH','provider':e.get('provider'),'stage':'LEAD_TO_QUALIFIED','value':lq})
        return out
    def trend_state(self,values):
        if len(values)<4: return 'UNKNOWN'
        changes=[values[i+1]-values[i] for i in range(len(values)-1)]
        if all(x<0 for x in changes): return 'DECLINING'
        if all(x>0 for x in changes): return 'IMPROVING'
        if max(values)-min(values) > max(1,abs(sum(values)/len(values))*0.4): return 'VOLATILE'
        return 'STABLE'
    def trend_signal(self,provider,values):
        s=self.trend_state(values); return {'signal_type':'PERFORMANCE_DECLINE' if s=='DECLINING' else ('PERFORMANCE_IMPROVEMENT' if s=='IMPROVING' else 'INSUFFICIENT_EVIDENCE'),'provider':provider,'trend':s}
    def learning_eligible(self,l): return l.get('status') in ('VALIDATED','ACTIVE') and l.get('confidence') not in ('LOW','INSUFFICIENT')
    def experiment_eligible(self,x): return x.get('status')=='COMPLETED' and x.get('valid') is True and x.get('result_state') in ('VARIANT_WINS','CONTROL_WINS','NO_MEANINGFUL_DIFFERENCE')
    def content_transfer_opportunity(self,l):
        cross=l.get('provider')!=l.get('target_provider'); conf='MEDIUM' if cross else l.get('learning_confidence','MEDIUM')
        return {'signal_type':'CONTENT_TRANSFER_OPPORTUNITY','source_provider':l.get('provider'),'target_provider':l.get('target_provider'),'confidence':conf,'experiment_required':cross,'evidence_refs':copy.deepcopy(l.get('evidence_refs') or [])}
    def adjust_for_conflict(self,x,conflicts=0):
        n=copy.deepcopy(x)
        if conflicts:
            n['priority_score']=max(0,int(n.get('priority_score',0))-15*conflicts); n['confidence']='MEDIUM' if n.get('confidence')=='HIGH' else 'LOW'
        return n
    def _freshness(self,e):
        return e.get('freshness') if e.get('freshness') in ('FRESH','AGING','STALE','EXPIRED') else 'FRESH'
    def _priority(self,quality,confidence,delta,freshness='FRESH',conflicts=0):
        score={'HIGH':35,'MEDIUM':25,'LOW':15,'INSUFFICIENT':0}.get(quality,0)+{'HIGH':25,'MEDIUM':18,'LOW':8}.get(confidence,0)
        score+=min(25,int(abs(delta or 0)*100)); score+=15 if freshness=='FRESH' else (8 if freshness=='AGING' else 0); score-=10*conflicts
        return max(0,min(100,score))
    def _signal_pair(self,comp,a,b):
        if not comp.get('comparable'): return []
        av=float(comp['value_a']); bv=float(comp['value_b']); higher_is_better=comp['objective']!='COST_EFFICIENCY'
        a_wins=av>=bv if higher_is_better else av<=bv
        win=a if a_wins else b; lose=b if a_wins else a; delta=abs(comp.get('relative_delta') or 0)
        base={'objective':comp['objective'],'scope':copy.deepcopy(comp['scope']),'baseline_type':'PEER_CHANNEL','evidence_quality':comp['data_quality'],'confidence':comp['confidence'],'freshness':'FRESH','relative_delta':delta,'experiment_required':False,'evidence_refs':list(win.get('evidence_refs') or [])+list(lose.get('evidence_refs') or [])}
        return [{**base,'signal_type':'CHANNEL_OUTPERFORMANCE','provider':win['provider'],'baseline_provider':lose['provider']},{**base,'signal_type':'CHANNEL_UNDERPERFORMANCE','provider':lose['provider'],'baseline_provider':win['provider']}]
    def preview(self,evidence,objective):
        cleaned=[]; contamination=[]
        for e in evidence:
            elig=self.eligible_evidence(e)
            if elig['eligible']: cleaned.append(copy.deepcopy(e))
            else: contamination.append({'signal_type':elig['reason'],'provider':e.get('provider'),'objective':objective,'scope':copy.deepcopy(e.get('scope',{})),'confidence':'LOW','evidence_quality':'INSUFFICIENT','freshness':self._freshness(e),'priority_score':0,'experiment_required':False,'evidence_refs':copy.deepcopy(e.get('evidence_refs') or [])})
        comparisons=[]; signals=list(contamination)
        for i in range(len(cleaned)):
            for j in range(i+1,len(cleaned)):
                c=self.compare_channels(cleaned[i],cleaned[j],objective); comparisons.append(c); signals.extend(self._signal_pair(c,cleaned[i],cleaned[j]))
        for s in signals:
            s.setdefault('priority_score',self._priority(s.get('evidence_quality','LOW'),s.get('confidence','LOW'),s.get('relative_delta',0),s.get('freshness','FRESH')))
        signal_core=[{k:v for k,v in s.items() if k not in ('created_at',)} for s in signals]
        payload={'version':VERSION,'objective':objective,'evidence':cleaned+[{**e,'upstream_mutated':False} for e in evidence if e not in cleaned],'comparisons':comparisons,'signals':signal_core}
        fp=hashlib.sha256(json.dumps(payload,sort_keys=True,separators=(',',':')).encode()).hexdigest(); iid=str(uuid.uuid5(uuid.NAMESPACE_URL,fp))
        return {'intelligence_id':iid,'fingerprint':fp,'version':VERSION,'objective':objective,'comparisons':comparisons,'signals':signal_core,'evidence_count':len(evidence),'created_at':'2026-08-20T00:00:00+00:00'}
    def evaluate(self,evidence,objective):
        p=self.preview(evidence,objective); old=self.store.find_fingerprint(p['fingerprint'])
        if old: return {**old,'deduplicated':True,'signals':[x for x in self.store.signals() if x.get('intelligence_id')==old['intelligence_id']] or p['signals']}
        iid=p['intelligence_id']; self.store.append_event(iid,'CROSS_CHANNEL_EVALUATION_STARTED',{'objective':objective})
        base={k:v for k,v in p.items() if k not in ('signals','comparisons')}; self.store.append_intelligence(base)
        for e in evidence:
            x=copy.deepcopy(e); x['upstream_mutated']=False; self.store.append_evidence(iid,x)
        for c in p['comparisons']: self.store.append_comparison(iid,c); self.store.append_event(iid,'CHANNEL_COMPARISON_CREATED',{'comparison_id':c['comparison_id']})
        for s in p['signals']:
            x=copy.deepcopy(s); x['intelligence_id']=iid; self.store.append_signal(iid,x)
            if s['signal_type']=='CHANNEL_OUTPERFORMANCE': self.store.append_event(iid,'CHANNEL_OUTPERFORMANCE_DETECTED',{'provider':s.get('provider')})
            elif s['signal_type']=='CHANNEL_UNDERPERFORMANCE': self.store.append_event(iid,'CHANNEL_UNDERPERFORMANCE_DETECTED',{'provider':s.get('provider')})
            elif s['signal_type']=='OPERATIONAL_EVIDENCE_CONTAMINATED': self.store.append_event(iid,'OPERATIONAL_EVIDENCE_CONTAMINATED',{'provider':s.get('provider')})
            o=self.create_opportunity(x); self.store.append_opportunity(iid,o)
        self.store.append_event(iid,'OPTIMIZATION_INTELLIGENCE_CREATED',{}); self.store.append_event(iid,'CROSS_CHANNEL_EVALUATION_COMPLETED',{})
        return {**base,'signals':[dict(x) for x in p['signals']],'deduplicated':False}
    def create_opportunity(self,signal):
        st=signal.get('signal_type'); typ={'CHANNEL_OUTPERFORMANCE':'EXPAND_TEST','CONTENT_TRANSFER_OPPORTUNITY':'TRANSFER_TEST','FUNNEL_WEAKNESS':'INVESTIGATE_FUNNEL','LEAD_QUALITY_WEAKNESS':'INVESTIGATE_LEAD_QUALITY','PERFORMANCE_DECLINE':'INVESTIGATE_DECLINE','INSUFFICIENT_EVIDENCE':'INSUFFICIENT_EVIDENCE'}.get(st,'MAINTAIN')
        raw=json.dumps(signal,sort_keys=True,separators=(',',':')); oid=str(uuid.uuid5(uuid.NAMESPACE_URL,hashlib.sha256(raw.encode()).hexdigest()))
        return {'opportunity_id':oid,'signal_type':st,'objective':signal.get('objective'),'source_provider':signal.get('provider'),'target_provider':signal.get('target_provider'),'scope':copy.deepcopy(signal.get('scope',{})),'expected_direction':'POSITIVE' if st=='CHANNEL_OUTPERFORMANCE' else 'UNKNOWN','estimated_opportunity':signal.get('relative_delta'),'confidence':signal.get('confidence','LOW'),'supporting_evidence':copy.deepcopy(signal.get('evidence_refs') or []),'contradicting_evidence':[],'experiment_required':bool(signal.get('experiment_required',False)),'priority_score':int(signal.get('priority_score',0)),'opportunity_type':typ,'created_at':'2026-08-20T00:00:00+00:00','expires_at':'2026-09-19T00:00:00+00:00'}
    def read_model(self):
        return {'signals':self.store.signals(),'opportunities':self.store.opportunities(),'comparisons':self.store.comparisons(),'history':self.store.events()}
    def handoff(self):
        sig=self.store.signals(); opp=self.store.opportunities()
        ranked=sorted(sig,key=lambda x:x.get('priority_score',0),reverse=True)
        return {'content_signals':[x for x in sig if x.get('content_id') or x.get('signal_type')=='CONTENT_TRANSFER_OPPORTUNITY'],'transfer_opportunities':[x for x in sig if x.get('signal_type')=='CONTENT_TRANSFER_OPPORTUNITY'],'format_signals':[],'funnel_performance':[x for x in sig if 'FUNNEL' in x.get('signal_type','')],'ranked_intelligence':ranked,'optimization_opportunities':opp,'confidence':ranked[0].get('confidence') if ranked else 'INSUFFICIENT','freshness':ranked[0].get('freshness') if ranked else 'FRESH','risk':'EVIDENCE_ONLY_NO_EXECUTION_AUTHORITY','experiment_required':any(x.get('experiment_required') for x in opp)}
