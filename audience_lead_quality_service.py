import hashlib, json, uuid
from src.foundations.audience_lead_quality_contracts import *

class AudienceLeadQualityService:
    version=VERSION
    POLICY_VERSION='ALQL_POLICY/v1'
    MIN_SEGMENT_SAMPLE=20
    MAX_UNKNOWN_ATTRIBUTION=0.50

    def __init__(self,store): self.store=store
    def _stable(self,obj): return json.dumps(obj,sort_keys=True,separators=(',',':'),default=str)
    def _hash(self,obj): return hashlib.sha256(self._stable(obj).encode()).hexdigest()
    def _uuid(self,kind,obj): return str(uuid.uuid5(uuid.NAMESPACE_URL,f'{VERSION}:{kind}:{self._hash(obj)}'))
    def _norm(self,x): return str(x or '').strip().upper().replace('-','_').replace(' ','_')
    def safe_rate(self,n,d):
        if n is None or d in (None,0): return None
        return round(float(n)/float(d),6)
    def stage_rank(self,stage): return STAGE_WEIGHTS.get(self._norm(stage),0)
    def quality_band(self,score):
        if score is None: return 'UNKNOWN'
        s=float(score)
        if s>=80:return 'VERY_HIGH'
        if s>=60:return 'HIGH'
        if s>=40:return 'MEDIUM'
        if s>=0:return 'LOW'
        return 'UNKNOWN'
    def sensitive_safe(self,payload): return not any(str(k).lower() in SENSITIVE_FIELDS for k in (payload or {}).keys())
    def secret_pii_safe(self,payload): return not any(str(k).lower() in PII_SECRET_FIELDS for k in (payload or {}).keys())
    def attribution_quality(self,x):
        r=float(x.get('attribution_unknown_rate',1.0) or 0)
        return 'INSUFFICIENT' if r>self.MAX_UNKNOWN_ATTRIBUTION else ('HIGH' if r<=0.1 else 'MEDIUM')
    def evidence_quality(self,x):
        if int(x.get('sample_size') or 0)<self.MIN_SEGMENT_SAMPLE:return 'INSUFFICIENT'
        q=self._norm(x.get('data_quality'))
        return q if q in ('HIGH','MEDIUM','LOW') else 'INSUFFICIENT'
    def lead_id_hash(self,lead_id): return self._hash({'lead_id':str(lead_id or '')})
    def quality_score(self,x):
        m=x.get('metrics') or {}
        stage=min(35,self.stage_rank(x.get('highest_stage'))*0.35)
        qualification=min(20,(self.safe_rate(m.get('qualified'),m.get('leads')) or 0)*60)
        viewing=min(15,(self.safe_rate(m.get('viewings_completed'),m.get('qualified')) or 0)*30)
        contract=min(15,(self.safe_rate(m.get('contracts'),m.get('qualified')) or 0)*40)
        transaction=min(10,(self.safe_rate(m.get('transactions'),m.get('contracts')) or 0)*20)
        attr={'HIGH':5,'MEDIUM':2}.get(self.attribution_quality(x),0)
        score=stage+qualification+viewing+contract+transaction+attr
        return round(max(0,min(100,score)),2)
    def evaluate(self,x):
        self.store.append_event('LEAD_QUALITY_EVALUATION_STARTED',{'provider':self._norm(x.get('provider')),'campaign_id':x.get('campaign_id')})
        m=x.get('metrics') or {}; score=self.quality_score(x)
        base={'lead_id_hash':self.lead_id_hash(x.get('lead_id')),'provider':self._norm(x.get('provider')),'campaign_id':x.get('campaign_id'),'content_id':x.get('content_id'),'metrics':m,'window':x.get('observation_window'),'refs':sorted(x.get('evidence_refs') or []),'policy':self.POLICY_VERSION}
        rec={
            'lead_quality_record_id':self._uuid('quality',base),'lead_id_hash':base['lead_id_hash'],'source_provider':self._norm(x.get('provider')),'campaign_id':x.get('campaign_id'),'content_id':x.get('content_id'),'audience_segment_id':x.get('audience_segment_id'),
            'current_stage':self._norm(x.get('current_stage')),'highest_stage':self._norm(x.get('highest_stage')),'qualified':bool(m.get('qualified')),'viewing_completed':bool(m.get('viewings_completed')),'contract_signed':bool(m.get('contracts')),'transaction_completed':bool(m.get('transactions')),
            'time_to_response':(x.get('durations') or {}).get('time_to_response'),'time_to_qualification':(x.get('durations') or {}).get('time_to_qualification'),'time_to_viewing':(x.get('durations') or {}).get('time_to_viewing'),'time_to_contract':(x.get('durations') or {}).get('time_to_contract'),
            'quality_score':score,'quality_band':self.quality_band(score),'attribution_quality':self.attribution_quality(x),'evidence_quality':self.evidence_quality(x),'freshness':'FRESH','evidence_refs':list(x.get('evidence_refs') or []),'upstream_mutated':False,
            'status':'ELIGIBLE'
        }
        if rec['evidence_quality']=='INSUFFICIENT': rec['status']='INSUFFICIENT_SAMPLE'
        elif rec['attribution_quality']=='INSUFFICIENT': rec['status']='ATTRIBUTION_UNCERTAIN'; self.store.append_event('ATTRIBUTION_UNCERTAIN',{'quality_record_id':rec['lead_quality_record_id']})
        self.store.append_quality(rec); self.store.append_event('LEAD_QUALITY_EVALUATION_COMPLETED',{'quality_record_id':rec['lead_quality_record_id']})
        return rec
    def quantity_quality_summary(self,a,b):
        def one(x):
            m=x.get('metrics') or {}; return {'leads':m.get('leads') or 0,'qualification_rate':self.safe_rate(m.get('qualified'),m.get('leads'))}
        return {'a':one(a),'b':one(b),'volume_is_quality':False}
    def segment_snapshot(self,x):
        m=x.get('metrics') or {}; sample=int(x.get('sample_size') or 0)
        base={'segment':x.get('audience_segment_id'),'provider':self._norm(x.get('provider')),'scope':x.get('scope') or {},'metrics':m,'window':x.get('observation_window'),'policy':self.POLICY_VERSION}
        rec={'segment_snapshot_id':self._uuid('segment',base),'audience_segment_id':x.get('audience_segment_id'),'provider':self._norm(x.get('provider')),'campaign_type':(x.get('scope') or {}).get('campaign_type'),'property_type':(x.get('scope') or {}).get('property_type'),'location':(x.get('scope') or {}).get('location'),'transaction_type':(x.get('scope') or {}).get('transaction_type'),'price_range':(x.get('scope') or {}).get('price_range'),'language':(x.get('scope') or {}).get('language'),'segment_version':'v1','sample_size':sample,'qualified_count':m.get('qualified') or 0,'viewing_count':m.get('viewings_completed') or 0,'contract_count':m.get('contracts') or 0,'transaction_count':m.get('transactions') or 0,'response_rate':self.safe_rate(m.get('responded'),m.get('leads')),'qualification_rate':self.safe_rate(m.get('qualified'),m.get('leads')),'viewing_rate':self.safe_rate(m.get('viewings_completed'),m.get('qualified')),'contract_rate':self.safe_rate(m.get('contracts'),m.get('qualified')),'transaction_rate':self.safe_rate(m.get('transactions'),m.get('contracts')),'status':'ELIGIBLE' if sample>=self.MIN_SEGMENT_SAMPLE else 'INSUFFICIENT_SAMPLE','upstream_mutated':False}
        self.store.append_segment(rec); self.store.append_event('AUDIENCE_SEGMENT_SNAPSHOT_CREATED',{'segment_snapshot_id':rec['segment_snapshot_id']})
        if rec['status']=='INSUFFICIENT_SAMPLE': self.store.append_event('INSUFFICIENT_SAMPLE',{'segment_snapshot_id':rec['segment_snapshot_id']})
        return rec
    def funnel_quality(self,x):
        m=x.get('metrics') or {}
        return {'LEAD_TO_QUALIFIED':self.safe_rate(m.get('qualified'),m.get('leads')),'QUALIFIED_TO_VIEWING':self.safe_rate(m.get('viewings_completed'),m.get('qualified')),'VIEWING_TO_CONTRACT':self.safe_rate(m.get('contracts'),m.get('viewings_completed')),'CONTRACT_TO_TRANSACTION':self.safe_rate(m.get('transactions'),m.get('contracts'))}
    def source_quality_signal(self,x):
        if self.evidence_quality(x)=='INSUFFICIENT': return {'signal_type':'INSUFFICIENT_EVIDENCE','direct_action_authority':False}
        q=self.safe_rate((x.get('metrics') or {}).get('qualified'),(x.get('metrics') or {}).get('leads')) or 0
        sig='HIGH_QUALITY_SOURCE' if q>=0.25 else 'LOW_QUALITY_SOURCE'
        self.store.append_event(f'{sig}_DETECTED',{'provider':self._norm(x.get('provider')),'qualification_rate':q})
        return {'signal_type':sig,'qualification_rate':q,'direct_action_authority':False}
    def content_quality_context(self,x):
        out=[]
        if float(x.get('engagement_rate') or 0)>=0.1: out.append('ENGAGEMENT_STRONG')
        if float(x.get('qualified_lead_rate') or 0)<0.1: out.append('LEAD_QUALITY_WEAK')
        return out
    def multi_touch_summary(self,x): return {'attribution_role':self._norm(x.get('attribution_role')),'single_channel_success':self._norm(x.get('attribution_role')) in ('DIRECT','LAST_TOUCH') and False,'preserve_assisted':True}
    def evidence_strength(self,x):
        metric=self._norm(x.get('experiment_primary_metric'))
        if x.get('experiment_valid') and self._norm(x.get('experiment_status'))=='COMPLETED' and metric in QUALITY_EXPERIMENT_METRICS:return 'VALID_EXPERIMENT'
        if self.attribution_quality(x) in ('HIGH','MEDIUM') and self.evidence_quality(x)!='INSUFFICIENT':return 'STRONG_ATTRIBUTED_CONVERSION'
        return 'SINGLE_OBSERVATION'
    def safe_scope(self,scope,requested=None):
        if self._norm(requested)=='GLOBAL' and any(v for v in (scope or {}).values()): return {'allowed':False,'reason':'LOCAL_TO_GLOBAL_BLOCKED','scope':dict(scope or {})}
        return {'allowed':True,'scope':dict(scope or {})}
    def same_scope(self,a,b):
        keys=('property_type','location','transaction_type','price_range','language','campaign_type')
        return all((a or {}).get(k)==(b or {}).get(k) for k in keys)
    def compare_sources(self,a,b):
        if not self.same_scope(a.get('scope') or {},b.get('scope') or {}): return {'comparable':False,'reason':'SCOPE_MISMATCH'}
        if a.get('observation_window')!=b.get('observation_window'): return {'comparable':False,'reason':'WINDOW_MISMATCH'}
        if min(int(a.get('sample_size') or 0),int(b.get('sample_size') or 0))<self.MIN_SEGMENT_SAMPLE:return {'comparable':False,'reason':'INSUFFICIENT_SAMPLE'}
        if self.attribution_quality(a)=='INSUFFICIENT' or self.attribution_quality(b)=='INSUFFICIENT':return {'comparable':False,'reason':'ATTRIBUTION_UNCERTAIN'}
        return {'comparable':True,'reason':'COMPARABLE','provider_a':self._norm(a.get('provider')),'provider_b':self._norm(b.get('provider'))}
    def conversion_speed(self,x): return {'time_to_qualification':(x.get('durations') or {}).get('time_to_qualification'),'time_to_viewing':(x.get('durations') or {}).get('time_to_viewing'),'time_to_contract':(x.get('durations') or {}).get('time_to_contract'),'fast_is_automatically_better':False}
    def normalize_reason(self,x):
        v=self._norm(x); return v if v in DISQUALIFIED_REASONS else 'OTHER'
    def aggregate_patterns(self,items):
        vals=[float(i.get('effect') or 0) for i in items]; return {'support_count':len(vals),'average_effect':sum(vals)/len(vals) if vals else None}
    def detect_conflict(self,items):
        if len(items)<2:return False
        first=items[0].get('scope') or {}; dirs={i.get('direction') for i in items if self.same_scope(first,i.get('scope') or {})}
        conflict='POSITIVE' in dirs and 'NEGATIVE' in dirs
        if conflict: self.store.append_conflict({'directions':sorted(dirs)}); self.store.append_event('AUDIENCE_LEARNING_CONFLICT_DETECTED',{'directions':sorted(dirs)})
        return conflict
    def trend_state(self,vals):
        vals=[float(v) for v in vals]
        if len(vals)<3:return 'UNKNOWN'
        if all(vals[i]>vals[i+1] for i in range(len(vals)-1)):return 'DECLINING'
        if all(vals[i]<vals[i+1] for i in range(len(vals)-1)):return 'IMPROVING'
        if max(vals)-min(vals)<=max(1,abs(sum(vals)/len(vals))*0.1):return 'STABLE'
        return 'VOLATILE'
    def _effect(self,evidence,metric):
        vals=[]
        for e in evidence:
            m=e.get('metrics') or {}
            mapping={'qualification_rate':self.safe_rate(m.get('qualified'),m.get('leads')),'viewing_rate':self.safe_rate(m.get('viewings_completed'),m.get('qualified')),'contract_rate':self.safe_rate(m.get('contracts'),m.get('qualified')),'transaction_rate':self.safe_rate(m.get('transactions'),m.get('contracts'))}
            if mapping.get(metric) is not None: vals.append(mapping[metric])
        return sum(vals)/len(vals) if vals else 0
    def preview_learning(self,evidence,pattern_type,metric='qualification_rate'):
        pattern_type=self._norm(pattern_type); scope=dict((evidence[0].get('scope') or {}) if evidence else {}); scope['provider']=self._norm(evidence[0].get('provider')) if evidence else None
        refs=sorted({r for e in evidence for r in (e.get('evidence_refs') or [])}); effect=self._effect(evidence,metric)
        base={'pattern_type':pattern_type,'scope':scope,'segment_id':evidence[0].get('audience_segment_id') if evidence else None,'metric':metric,'refs':refs,'policy':self.POLICY_VERSION}; fp=self._hash(base)
        direction='POSITIVE' if effect>0 else ('NEGATIVE' if effect<0 else 'NEUTRAL')
        return {'audience_learning_id':self._uuid('learning',base),'fingerprint':fp,'pattern_type':pattern_type,'scope':scope,'segment_id':base['segment_id'],'objective':'LEAD_QUALITY','metric':metric,'direction':direction,'observed_effect':round(effect,6),'sample_size':sum(int(e.get('sample_size') or 0) for e in evidence),'support_count':len(evidence),'contradiction_count':0,'confidence':'HIGH' if len(evidence)>=3 else ('MEDIUM' if len(evidence)>=2 else 'LOW'),'evidence_quality':'HIGH' if all(self.evidence_quality(e)!='INSUFFICIENT' for e in evidence) else 'INSUFFICIENT','attribution_quality':'HIGH' if all(self.attribution_quality(e)=='HIGH' for e in evidence) else 'MEDIUM','freshness':'FRESH','status':'CANDIDATE','source_ids':[e.get('campaign_id') or e.get('content_id') for e in evidence],'evidence_refs':refs,'created_at':'2026-08-20T00:00:00+00:00','expires_at':'2026-11-18T00:00:00+00:00','policy_version':self.POLICY_VERSION,'crm_status_authority':False,'sales_authority':False,'targeting_authority':False,'upstream_mutated':False}
    def store_learning(self,learning):
        out=self.store.append_learning(learning)
        if not out.get('deduplicated'):
            for ref in learning.get('evidence_refs') or []: self.store.append_evidence(learning['audience_learning_id'],{'evidence_ref':ref})
            self.store.append_event('AUDIENCE_LEARNING_CREATED',{'learning_id':learning['audience_learning_id']})
        return out
    def authority_summary(self): return {'score_is_sales_authority':False,'crm_status_authority':False,'sales_assignment_authority':False,'auto_contact_authority':False,'audience_targeting_authority':False,'budget_mutation_authority':False,'publishing_authority':False,'optimization_authority':False,'individual_rejection_authority':False}
    def read_model(self):
        qs=self.store.quality_records(); segs=self.store.segments(); learn=self.store.learnings()
        return {'sources':qs,'segments':segs,'patterns':learn,'conflicts':self.store.conflicts(),'history':self.store.history(),'quality_bands':QUALITY_BANDS}
    def handoff(self):
        r=self.read_model(); return {'source_quality':r['sources'],'segment_quality':r['segments'],'funnel_dropoff':[x for x in self.store.history() if x.get('signal_type')=='FUNNEL_DROPOFF'],'quality_trend':'EVIDENCE_BOUND','confidence':'EVIDENCE_BOUND','freshness':'FRESH','cost_compatible_quality_evidence':r['sources'],'experiment_required':True,'lead_quality_intelligence':r['patterns'],'sales_authority':False,'targeting_authority':False,'optimization_authority':False}
