import hashlib, json, uuid
from datetime import datetime, timezone, timedelta
from src.foundations.content_performance_learning_contracts import *

class ContentPerformanceLearningService:
    version=VERSION
    MIN_SAMPLE=20
    MAX_UNKNOWN_ATTRIBUTION=0.50
    POLICY_VERSION='CPL_POLICY/v1'

    def __init__(self, store): self.store=store
    def _stable(self,obj): return json.dumps(obj,sort_keys=True,separators=(',',':'),default=str)
    def _hash(self,obj): return hashlib.sha256(self._stable(obj).encode()).hexdigest()
    def _uuid(self,kind,obj): return str(uuid.uuid5(uuid.NAMESPACE_URL,f'{VERSION}:{kind}:{self._hash(obj)}'))
    def safe_rate(self,n,d):
        if n is None or d in (None,0): return None
        return round(float(n)/float(d),6)
    def _norm(self,x): return str(x or '').strip().upper().replace('-','_').replace(' ','_')
    def classify_format(self,x):
        v=self._norm(x); return v if v in CONTENT_FORMATS else 'UNKNOWN'
    def classify_topic(self,x):
        v=self._norm(x); return v if v in CONTENT_TOPICS else 'OTHER'
    def classify_headline(self,x):
        v=self._norm(x); return v if v in HEADLINE_TYPES else 'OTHER'
    def classify_cta(self,x):
        v=self._norm(x); return v if v in CTA_TYPES else 'OTHER'
    def primary_metric(self,objective):
        return {'REACH':'views','ENGAGEMENT':'engagements','TRAFFIC':'clicks','LEAD_GENERATION':'leads','QUALIFIED_LEADS':'qualified_leads','VIEWINGS':'viewings','CONTRACTS':'contracts','TRANSACTIONS':'transactions','REVENUE':'revenue'}.get(self._norm(objective),'qualified_leads')
    def content_binding(self,c):
        return self._hash({'content_id':c.get('content_id'),'content_version':c.get('content_version'),'payload_hash':c.get('payload_hash'),'asset_hash':c.get('asset_hash')})
    def extract_features(self,c):
        rec={
            'content_id':c.get('content_id'),'content_version':c.get('content_version'),'provider':self._norm(c.get('provider')),'campaign_id':c.get('campaign_id'),
            'content_format':self.classify_format(c.get('content_format')),'content_topic':self.classify_topic(c.get('content_topic')),
            'headline_type':self.classify_headline(c.get('headline_type')),'cta_type':self.classify_cta(c.get('cta_type')),'language':self._norm(c.get('language')),
            'content_length':c.get('content_length'),'visual_type':self._norm(c.get('visual_type')),'video_length':c.get('video_length'),
            'posting_day':self._norm(c.get('posting_day')),'posting_hour':c.get('posting_hour'),'scope':dict(c.get('scope') or {}),
            'payload_hash':c.get('payload_hash'),'asset_hash':c.get('asset_hash'),'binding_hash':self.content_binding(c),
            'provenance':{'classification':'PROVIDED_OR_NORMALIZED','ai_authority':False}
        }
        rec['feature_hash']=self._hash(rec)
        self.store.append_feature(rec)
        self.store.append_event('CONTENT_FEATURE_EXTRACTED',{'content_id':rec['content_id'],'feature_hash':rec['feature_hash']})
        return rec
    def attribution_quality(self,c):
        r=float(c.get('attribution_unknown_rate',1.0) or 0)
        return 'INSUFFICIENT' if r>self.MAX_UNKNOWN_ATTRIBUTION else ('HIGH' if r<=0.1 else 'MEDIUM')
    def evidence_quality(self,c):
        q=self._norm(c.get('data_quality'))
        if int(c.get('sample_size') or 0)<self.MIN_SAMPLE: return 'INSUFFICIENT'
        if q in ('HIGH','MEDIUM','LOW'): return q
        return 'INSUFFICIENT'
    def evaluate_content(self,c):
        self.store.append_event('CONTENT_EVALUATION_STARTED',{'content_id':c.get('content_id')})
        m=dict(c.get('metrics') or {}); views=m.get('views'); engagements=m.get('engagements'); clicks=m.get('clicks'); leads=m.get('leads'); ql=m.get('qualified_leads'); contracts=m.get('contracts')
        binding=self.content_binding(c)
        base={'binding':binding,'objective':self._norm(c.get('objective')),'metrics':m,'window':c.get('observation_window'),'evidence_refs':sorted(c.get('evidence_refs') or [])}
        rec={
            'content_performance_id':self._uuid('performance',base),'content_id':c.get('content_id'),'content_version':c.get('content_version'),'provider':self._norm(c.get('provider')),
            'objective':self._norm(c.get('objective')),'views':views,'engagements':engagements,'clicks':clicks,'leads':leads,'qualified_leads':ql,'viewings':m.get('viewings'),'contracts':contracts,'transactions':m.get('transactions'),'revenue':m.get('revenue'),'cost':m.get('cost'),
            'engagement_rate':self.safe_rate(engagements,views),'click_rate':self.safe_rate(clicks,views),'lead_rate':self.safe_rate(leads,clicks),'qualified_lead_rate':self.safe_rate(ql,leads),'conversion_rate':self.safe_rate(contracts,ql),
            'sample_size':int(c.get('sample_size') or 0),'observation_window':c.get('observation_window'),'evidence_quality':self.evidence_quality(c),'attribution_quality':self.attribution_quality(c),'freshness':'FRESH','evidence_refs':list(c.get('evidence_refs') or []),
            'eligible_for_business_learning': self.evidence_quality(c)!='INSUFFICIENT' and self.attribution_quality(c)!='INSUFFICIENT','upstream_mutated':False
        }
        rec['status']='INSUFFICIENT_SAMPLE' if rec['sample_size']<self.MIN_SAMPLE else ('ATTRIBUTION_INSUFFICIENT' if rec['attribution_quality']=='INSUFFICIENT' else 'ELIGIBLE')
        self.store.append_performance(rec); self.store.append_event('CONTENT_EVALUATION_COMPLETED',{'content_id':c.get('content_id'),'performance_id':rec['content_performance_id']})
        return rec
    def funnel_evaluation(self,c):
        m=c.get('metrics') or {}; out=[]
        if self.safe_rate(m.get('engagements'),m.get('views')) is not None and self.safe_rate(m.get('engagements'),m.get('views'))>=0.1: out.append('ENGAGEMENT_STRONG')
        if self.safe_rate(m.get('qualified_leads'),m.get('leads')) is not None and self.safe_rate(m.get('qualified_leads'),m.get('leads'))<0.1: out.append('LEAD_QUALITY_WEAK')
        return out
    def feature_evidence_strength(self,c):
        if c.get('experiment_valid') and self._norm(c.get('experiment_status'))=='COMPLETED': return 'VALID_EXPERIMENT'
        return 'OBSERVATIONAL_ASSOCIATION'
    def evidence_rank(self,c): return {'VALID_EXPERIMENT':3,'REPEATED_OBSERVATION':2,'OBSERVATIONAL_ASSOCIATION':1}.get(self.feature_evidence_strength(c),0)
    def _feature_values(self,c):
        return {'HEADLINE':self.classify_headline(c.get('headline_type')),'CTA':self.classify_cta(c.get('cta_type')),'FORMAT':self.classify_format(c.get('content_format')),'TOPIC':self.classify_topic(c.get('content_topic')),'LANGUAGE':self._norm(c.get('language')),'LENGTH':c.get('content_length'),'VISUAL':self._norm(c.get('visual_type')),'VIDEO_LENGTH':c.get('video_length'),'POSTING_TIME':f"{self._norm(c.get('posting_day'))}:{c.get('posting_hour')}"}
    def same_scope(self,a,b):
        keys=('property_type','location','transaction_type','price_range','language','campaign_type','audience_segment')
        return all((a or {}).get(k)==(b or {}).get(k) for k in keys)
    def compare_content(self,a,b):
        if self._norm(a.get('provider'))!=self._norm(b.get('provider')): return {'comparable':False,'reason':'PROVIDER_MISMATCH','confounded':False,'changed_features':[]}
        if self._norm(a.get('objective'))!=self._norm(b.get('objective')): return {'comparable':False,'reason':'OBJECTIVE_MISMATCH','confounded':False,'changed_features':[]}
        if not self.same_scope(a.get('scope') or {},b.get('scope') or {}): return {'comparable':False,'reason':'SCOPE_MISMATCH','confounded':False,'changed_features':[]}
        if a.get('observation_window')!=b.get('observation_window'): return {'comparable':False,'reason':'OBSERVATION_WINDOW_MISMATCH','confounded':False,'changed_features':[]}
        va,vb=self._feature_values(a),self._feature_values(b); changed=[k for k in FEATURE_TYPES if va.get(k)!=vb.get(k)]
        conf=len(changed)>1
        return {'comparable':True,'reason':'CONTENT_CONFOUNDING_DETECTED' if conf else 'COMPARABLE','confounded':conf,'changed_features':changed,'binding_a':self.content_binding(a),'binding_b':self.content_binding(b)}
    def safe_scope(self,scope,requested=None):
        if self._norm(requested)=='GLOBAL' and any(v for v in (scope or {}).values()): return {'allowed':False,'reason':'LOCAL_TO_GLOBAL_BLOCKED','scope':dict(scope or {})}
        return {'allowed':True,'scope':dict(scope or {})}
    def learning_direction(self,effect):
        if effect is None: return 'UNKNOWN'
        if abs(float(effect))<1e-9: return 'NEUTRAL'
        return 'POSITIVE' if float(effect)>0 else 'NEGATIVE'
    def aggregate_patterns(self,items):
        vals=[float(x.get('effect') or 0) for x in items]; return {'support_count':len(vals),'average_effect':sum(vals)/len(vals) if vals else None}
    def _learning_effect(self,evidence,feature_type,feature_value,objective):
        vals=[]; metric=self.primary_metric(objective)
        for e in evidence:
            if self._feature_values(e).get(feature_type)!=feature_value: continue
            m=e.get('metrics') or {}; denom=(m.get('leads') if metric=='qualified_leads' else m.get('clicks') if metric=='leads' else m.get('views'))
            val=self.safe_rate(m.get(metric),denom) if metric in ('qualified_leads','leads') else m.get(metric)
            if val is not None: vals.append(float(val))
        return sum(vals)/len(vals) if vals else 0.0
    def preview_learning(self,evidence,feature_type,feature_value,objective):
        feature_type=self._norm(feature_type); feature_value=self._norm(feature_value); objective=self._norm(objective)
        scope=dict((evidence[0].get('scope') or {}) if evidence else {}); scope['provider']=self._norm(evidence[0].get('provider')) if evidence else None
        refs=sorted({r for e in evidence for r in (e.get('evidence_refs') or [])}); effect=self._learning_effect(evidence,feature_type,feature_value,objective)
        base={'feature_type':feature_type,'feature_value':feature_value,'scope':scope,'objective':objective,'evidence_refs':refs,'policy':self.POLICY_VERSION}
        fp=self._hash(base)
        return {'content_learning_id':self._uuid('learning',base),'fingerprint':fp,'feature_type':feature_type,'feature_value':feature_value,'scope':scope,'objective':objective,'metric':self.primary_metric(objective),'direction':self.learning_direction(effect),'observed_effect':round(effect,6),'support_count':len(evidence),'contradiction_count':0,'confidence':'HIGH' if len(evidence)>=3 else ('MEDIUM' if len(evidence)>=2 else 'LOW'),'evidence_quality':'HIGH' if all(self.evidence_quality(e)!='INSUFFICIENT' for e in evidence) else 'INSUFFICIENT','freshness':'FRESH','source_type':'EXPERIMENTAL' if any(self.feature_evidence_strength(e)=='VALID_EXPERIMENT' for e in evidence) else 'OBSERVATIONAL','source_ids':[e.get('content_id') for e in evidence],'evidence_refs':refs,'status':'CANDIDATE','created_at':'2026-08-20T00:00:00+00:00','expires_at':'2026-11-18T00:00:00+00:00','policy_version':self.POLICY_VERSION,'optimization_authority':False,'publishing_authority':False,'upstream_mutated':False}
    def extract_learning(self,evidence,feature_type,feature_value,objective): return self.preview_learning(evidence,feature_type,feature_value,objective)
    def store_learning(self,learning):
        out=self.store.append_learning(learning)
        if not out.get('deduplicated'):
            for ref in learning.get('evidence_refs') or []: self.store.append_evidence(learning['content_learning_id'],{'evidence_ref':ref})
            self.store.append_event('CONTENT_LEARNING_CREATED',{'learning_id':learning['content_learning_id']})
        return out
    def detect_conflict(self,items):
        if len(items)<2: return False
        first=items[0].get('scope') or {}; dirs=set()
        for x in items:
            if not self.same_scope(first,x.get('scope') or {}): continue
            dirs.add(x.get('direction'))
        conflict='POSITIVE' in dirs and 'NEGATIVE' in dirs
        if conflict: self.store.append_conflict({'directions':sorted(dirs)})
        return conflict
    def transfer_hypothesis(self,x):
        cross=self._norm(x.get('source_provider'))!=self._norm(x.get('target_provider'))
        return {**dict(x),'experiment_required':cross,'authority':'HYPOTHESIS_ONLY','publishing_authority':False}
    def content_quality_score(self,c):
        m=c.get('metrics') or {}; objective=self._norm(c.get('objective')); metric=self.primary_metric(objective)
        perf=0
        if metric=='qualified_leads': perf=min(35,(self.safe_rate(m.get('qualified_leads'),m.get('leads')) or 0)*100)
        elif metric=='contracts': perf=min(35,(self.safe_rate(m.get('contracts'),m.get('qualified_leads')) or 0)*100)
        else: perf=min(35,float(m.get(metric) or 0)/max(float(c.get('sample_size') or 1),1)*35)
        leadq=min(20,(self.safe_rate(m.get('qualified_leads'),m.get('leads')) or 0)*100)
        evidence={'HIGH':15,'MEDIUM':10,'LOW':5}.get(self.evidence_quality(c),0)
        attr={'HIGH':15,'MEDIUM':8}.get(self.attribution_quality(c),0)
        sample=min(15,int(c.get('sample_size') or 0)/10)
        return round(max(0,min(100,perf+leadq+evidence+attr+sample)),2)
    def trend_state(self,vals):
        vals=[float(x) for x in vals]
        if len(vals)<3:return 'UNKNOWN'
        if all(vals[i]>vals[i+1] for i in range(len(vals)-1)): return 'DECLINING'
        if all(vals[i]<vals[i+1] for i in range(len(vals)-1)): return 'IMPROVING'
        if max(vals)-min(vals)<=max(1,abs(sum(vals)/len(vals))*0.1): return 'STABLE'
        return 'VOLATILE'
    def detect_fatigue(self,engagement,clicks,leads):
        declining=all(self.trend_state(x)=='DECLINING' for x in (engagement,clicks,leads))
        rec={'signal_type':'CONTENT_FATIGUE_SIGNAL' if declining else 'INSUFFICIENT_EVIDENCE','experiment_required':True,'direct_action_authority':False}
        if declining: self.store.append_fatigue(rec); self.store.append_event('CONTENT_FATIGUE_DETECTED',rec)
        return rec
    def secret_pii_safe(self,payload):
        bad={'api_key','token','access_token','password','email','phone','viewer_identity','message_body'}
        return not any(k.lower() in bad for k in payload.keys())
    def authority_summary(self): return {'publishing_authority':False,'optimization_authority':False,'budget_mutation_authority':False,'provider_activation_authority':False,'score_is_publish_authority':False,'ai_can_validate_learning':False,'ai_can_publish':False}
    def read_model(self):
        perfs=self.store.performances(); learn=self.store.learnings()
        return {'top_content':sorted(perfs,key=lambda x:x.get('qualified_lead_rate') or 0,reverse=True),'feature_performance':self.store.features(),'patterns':learn,'conflicts':self.store.conflicts(),'fatigue_signals':self.store.fatigue(),'history':self.store.history()}
    def handoff(self):
        r=self.read_model(); return {'content_patterns':r['patterns'],'feature_performance':r['feature_performance'],'lead_quality_context':r['top_content'],'fatigue_signals':r['fatigue_signals'],'ranked_content_intelligence':r['top_content'],'confidence':'EVIDENCE_BOUND','freshness':'FRESH','experiment_required':True,'publishing_authority':False,'optimization_authority':False}
