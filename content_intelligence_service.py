# -*- coding: utf-8 -*-
from __future__ import annotations
import json,math,re
from datetime import datetime,timezone
from statistics import mean,pstdev
from urllib.parse import quote
from src.foundations.campaign_performance_contracts import GOAL_KPI_MAPPING
from campaign_performance_service import resolve_goal_type,calculate_trend
from src.foundations.content_intelligence_contracts import *
from content_intelligence_comparator import historical_content_median,classify_content_relative_position

DISCLAIMER='NOT REAL CONTENT PERFORMANCE'

def _finite(v):
    if v is None: return None
    try:
        x=float(v); return x if math.isfinite(x) else None
    except (TypeError,ValueError): return None

def resolve_content_goal_kpis(*,goal_type,content_metrics,content_kpis):
    mapping=GOAL_KPI_MAPPING[str(goal_type).upper()]; merged={}
    for src in (content_kpis or {},content_metrics or {}):
        src=src.get('kpis',src)
        for k,v in src.items():
            if isinstance(v,dict): merged[k]=v.get('value') if v.get('availability','AVAILABLE')=='AVAILABLE' else None
            else: merged[k]=v
    def item(name):
        v=_finite(merged.get(name)); return {'name':name,'value':v,'availability':'AVAILABLE' if v is not None else 'INSUFFICIENT_DATA'}
    return {'primary':item(mapping['primary']),'secondary':[item(x) for x in mapping['secondary']]}

def _ratio(n,d):
    n=_finite(n); d=_finite(d)
    if n is None or d is None or d<=0: return {'value':None,'state':'INSUFFICIENT_DATA'}
    return {'value':max(0.0,n/d),'state':'AVAILABLE'}

def calculate_content_channel_contribution(content_value,channel_value): return _ratio(content_value,channel_value)
def calculate_content_campaign_contribution(content_value,campaign_value): return _ratio(content_value,campaign_value)

def _score(v):
    v=_finite(v); return None if v is None else max(0.0,min(100.0,v))

def calculate_content_effectiveness(*,primary_component,secondary_components,channel_contribution,campaign_contribution,engagement_quality,data_quality,analysis_version=CONTENT_INTELLIGENCE_VERSION):
    if analysis_version!=CONTENT_INTELLIGENCE_VERSION: raise ValueError('CONTENT_INTELLIGENCE_VERSION_UNSUPPORTED')
    sec=[_score(x.get('score')) for x in (secondary_components or [])]; sec=[x for x in sec if x is not None]
    def pct(c): return None if not c or c.get('value') is None else _score(float(c['value'])*100)
    q=_score((data_quality or {}).get('score'))
    if q is None and (data_quality or {}).get('valid_ratio') is not None: q=_score(float(data_quality['valid_ratio'])*100)
    vals={'primary':_score((primary_component or {}).get('score')),'secondary':mean(sec) if sec else None,'channel_contribution':pct(channel_contribution),'campaign_contribution':pct(campaign_contribution),'engagement_quality':_score((engagement_quality or {}).get('score')),'quality':q}
    avail={k:v for k,v in vals.items() if v is not None}; total=sum(EFFECTIVENESS_WEIGHTS[k] for k in avail)
    if not avail or total<=0: return {'score':None,'breakdown':{},'normalized_weights':{},'unavailable_components':list(vals),'analysis_version':analysis_version}
    weights={k:EFFECTIVENESS_WEIGHTS[k]/total for k in avail}; score=sum(avail[k]*weights[k] for k in avail)
    return {'score':round(score,4),'breakdown':{k:round(avail[k]*weights[k],4) for k in avail},'raw_component_scores':avail,'normalized_weights':weights,'unavailable_components':[k for k,v in vals.items() if v is None],'analysis_version':analysis_version}

def classify_content_performance(score,*,sufficient_data=True):
    s=_finite(score)
    if not sufficient_data or s is None: return 'INSUFFICIENT_DATA'
    if s>=85:return 'EXCEPTIONAL'
    if s>=70:return 'STRONG'
    if s>=45:return 'AVERAGE'
    return 'WEAK'

def calculate_content_trend(values): return calculate_trend(values)

def calculate_content_consistency(values,*,analysis_version=CONTENT_INTELLIGENCE_VERSION):
    if analysis_version!=CONTENT_INTELLIGENCE_VERSION: raise ValueError('CONTENT_INTELLIGENCE_VERSION_UNSUPPORTED')
    vals=[_finite(x) for x in values]; vals=[x for x in vals if x is not None]
    if len(vals)<4:return 'INSUFFICIENT_DATA'
    avg=mean(vals)
    if avg==0:return 'CONSISTENT' if max(vals)==0 else 'VOLATILE'
    cv=abs(pstdev(vals)/avg)
    if cv<=CONSISTENCY_CV_THRESHOLDS['CONSISTENT_MAX']: return 'CONSISTENT'
    if cv<=CONSISTENCY_CV_THRESHOLDS['VARIABLE_MAX']: return 'VARIABLE'
    return 'VOLATILE'

def calculate_content_longevity(values,*,analysis_version=CONTENT_INTELLIGENCE_VERSION):
    if analysis_version!=CONTENT_INTELLIGENCE_VERSION: raise ValueError('CONTENT_INTELLIGENCE_VERSION_UNSUPPORTED')
    vals=[max(0.0,_finite(x) or 0.0) for x in values]
    if len(vals)<4 or sum(vals)<=0:return 'INSUFFICIENT_DATA'
    total=sum(vals); n=len(vals); q=max(1,n//2); early=sum(vals[:q])/total; late=sum(vals[-q:])/total
    active=sum(v>0 for v in vals)
    if active<=max(1,n//3): return 'SHORT_LIVED'
    if early>=0.65 and late<=0.35:return 'PEAKED_EARLY'
    if late>=0.60 and late>early*1.25:return 'LATE_GROWTH'
    return 'SUSTAINED'

def extract_content_attributes(record):
    r=record or {}; text=str(r.get('caption') or r.get('content_body') or '')
    length=len(text); bucket='SHORT' if length<100 else ('MEDIUM' if length<300 else 'LONG')
    assets=r.get('assets') or []
    return {'content_type':str(r.get('content_type') or 'UNKNOWN').upper(),'format':r.get('format'),'channel':str(r.get('channel') or '').upper(),'campaign_goal':r.get('campaign_goal'),'template':r.get('template'),'language':r.get('language'),'asset_count':int(r.get('asset_count') or len(assets)),'has_video':bool(r.get('has_video') or any(str(x).lower().endswith(('.mp4','.mov','.webm')) for x in assets)),'has_image':bool(r.get('has_image') or any(str(x).lower().endswith(('.jpg','.jpeg','.png','.webp')) for x in assets)),'caption_length_bucket':bucket,'headline_present':bool(r.get('headline') or r.get('title')),'cta_present':bool(r.get('cta_present') or re.search(r'\b(contact|message|inquire|book|visit|learn more|call)\b',text,re.I))}

def observational_pattern(label,value): return {'label':str(label),'observation':f'{label} showed {value} in simulated data','causal_claim':False}

def derive_content_aggregate_state(states):
    vals=[str((x or {}).get('state','NOT_READY')).upper() for x in states]
    if not vals or all(x=='NOT_READY' for x in vals): return 'NOT_READY'
    if any(x=='ANALYZING' for x in vals):return 'ANALYZING'
    av=sum(x=='AVAILABLE' for x in vals); fail=sum(x=='FAILED' for x in vals); ready=sum(x=='READY' for x in vals)
    if av==len(vals):return 'AVAILABLE'
    if av>0 and fail>0:return 'PARTIAL'
    if av==0 and fail>0 and ready==0:return 'FAILED'
    return 'READY'

class ContentIntelligenceService:
    def __init__(self,base_store,metric_store,performance_store,channel_store,content_store,campaign_store=None):
        self.base_store=base_store; self.metric_store=metric_store; self.performance_store=performance_store; self.channel_store=channel_store; self.content_store=content_store; self.campaign_store=campaign_store or base_store
    def _campaign(self,cid):
        c=self.base_store.get_campaign(cid) if hasattr(self.base_store,'get_campaign') else None
        if c is None: raise ValueError('CAMPAIGN_NOT_FOUND')
        return c
    def _brief(self,cid):
        try:
            with self.base_store._connect() as c: r=c.execute('SELECT * FROM marketing_campaign_briefs WHERE campaign_id=? ORDER BY version DESC LIMIT 1',(str(cid),)).fetchone()
            return dict(r) if r else {}
        except Exception:return {}
    def _content_events(self,cid,ref,channel=None): return self.metric_store.list_metric_events(campaign_id=cid,channel=channel,content_ref=ref)
    def _content_kpis(self,cid,ref):
        with self.metric_store._connect() as c: r=c.execute('SELECT * FROM marketing_content_kpi_snapshots WHERE campaign_id=? AND scope_key=? ORDER BY calculated_at DESC LIMIT 1',(str(cid),str(ref))).fetchone()
        if not r:return {}
        d=dict(r); d['kpis']=json.loads(d.pop('snapshot_json')); return d
    def _content_metrics(self,cid,ref,channel):
        out={}
        for e in self._content_events(cid,ref,channel):out[e['metric_type']]=float(out.get(e['metric_type'],0))+float(e['metric_value'])
        return out
    def _scope_total(self,cid,name,channel=None):
        events=self.metric_store.list_metric_events(campaign_id=cid,channel=channel)
        raw={'reach','impressions','views','engagements','clicks','inquiries','leads','qualified_leads','appointments','conversions','spend','revenue'}
        if name in raw:return sum(float(e['metric_value']) for e in events if e['metric_type']==name)
        from marketing_kpi_service import MarketingKPIService
        m={}
        for e in events:m[e['metric_type']]=float(m.get(e['metric_type'],0))+float(e['metric_value'])
        return (MarketingKPIService().calculate(m).get(name) or {}).get('value')
    def _daily(self,cid,ref,channel,name):
        events=self._content_events(cid,ref,channel); by={}
        for e in events:
            day=str(e['occurred_at'])[:10]; by.setdefault(day,{})[e['metric_type']]=by.setdefault(day,{}).get(e['metric_type'],0)+float(e['metric_value'])
        if name in {'reach','impressions','views','engagements','clicks','inquiries','leads','qualified_leads','appointments','conversions'}:return [m.get(name) for _,m in sorted(by.items())]
        from marketing_kpi_service import MarketingKPIService
        return [(MarketingKPIService().calculate(m).get(name) or {}).get('value') for _,m in sorted(by.items())]
    def resolve_content_evidence(self,cid,channel,ref,version='v1'):
        events=self._content_events(cid,ref,channel)
        if not events:return {'status':'NOT_READY','events':[]}
        quality=sum(e.get('quality')=='VALID' for e in events)/len(events)
        ctype='MASTER_ADAPTATION' if str(ref).endswith(':MASTER_ADAPTATION') else 'UNKNOWN'
        return {'status':'AVAILABLE','events':events,'identity':canonicalize_content_identity(campaign_id=cid,channel=channel,content_ref=ref,content_type=ctype,content_version=version),'source_type':events[0].get('source_type','SIMULATED'),'quality':{'valid_ratio':quality,'sufficient':quality>0}}
    def _content_refs(self,cid):
        seen=[]
        for e in self.metric_store.list_metric_events(campaign_id=cid):
            key=(e['channel'],e['content_ref'])
            if e['content_ref'] and key not in seen:seen.append(key)
        return seen
    @staticmethod
    def _norm(v,lower=False):
        x=_finite(v)
        if x is None:return None
        if lower and x>0:return max(0,min(100,100/(1+x/100)))
        return max(0,min(100,x if x<=100 else 100))
    def analyze_content(self,cid,channel,ref,version='v1',*,calculated_at=None):
        channel=str(channel).upper(); campaign=self._campaign(cid)
        if self.metric_store.get_state(cid).get('state')!='AVAILABLE' or self.performance_store.get_state(cid).get('state')!='AVAILABLE':
            self.content_store.set_content_state(cid,channel,ref,version,'NOT_READY'); raise ValueError('CONTENT_INTELLIGENCE_NOT_READY')
        chstate=self.channel_store.get_channel_state(cid,channel).get('state')
        if chstate!='AVAILABLE': self.content_store.set_content_state(cid,channel,ref,version,'NOT_READY'); raise ValueError('CONTENT_CHANNEL_NOT_AVAILABLE')
        ev=self.resolve_content_evidence(cid,channel,ref,version)
        if ev['status']!='AVAILABLE': self.content_store.set_content_state(cid,channel,ref,version,'NOT_READY'); raise ValueError('CONTENT_EVIDENCE_REQUIRED')
        self.content_store.set_content_state(cid,channel,ref,version,'ANALYZING'); self.content_store.append_audit(cid,channel,ref,version,'CONTENT_ANALYSIS_STARTED',{'analysis_version':CONTENT_INTELLIGENCE_VERSION})
        try:
            goal=resolve_goal_type(campaign,self._brief(cid)); metrics=self._content_metrics(cid,ref,channel); kpis=self._content_kpis(cid,ref); resolved=resolve_content_goal_kpis(goal_type=goal,content_metrics=metrics,content_kpis=kpis.get('kpis',{})); primary=resolved['primary']
            chcon=calculate_content_channel_contribution(primary['value'],self._scope_total(cid,primary['name'],channel)); campcon=calculate_content_campaign_contribution(primary['value'],self._scope_total(cid,primary['name']))
            secondary=[{'name':x['name'],'score':self._norm(x['value'],x['name'] in {'cpl','cpa'})} for x in resolved['secondary']]
            eq=self._norm((kpis.get('kpis',{}).get('engagement_rate') or {}).get('value') if kpis else None)
            eff=calculate_content_effectiveness(primary_component={'score':self._norm(primary['value'])},secondary_components=secondary,channel_contribution=chcon,campaign_contribution=campcon,engagement_quality={'score':eq},data_quality=ev['quality'])
            daily=self._daily(cid,ref,channel,primary['name']); trend=calculate_content_trend(daily); consistency=calculate_content_consistency(daily); longevity=calculate_content_longevity(daily)
            identity=ev['identity']; attributes=extract_content_attributes({**identity,'campaign_goal':goal})
            provisional={'campaign_id':str(cid),'channel':channel,'content_ref':ref,'content_type':identity['content_type'],'content_version':version,'goal_type':goal,'effectiveness_score':eff['score'],'source_type':ev['source_type'],'metric_definition_version':kpis.get('definition_version','v1'),'analysis_version':CONTENT_INTELLIGENCE_VERSION}
            hist=historical_content_median(provisional,self.content_store.list_snapshots()); rel=classify_content_relative_position(eff['score'],hist.get('baseline_value'))
            snap={**provisional,'primary_kpi':primary['name'],'primary_kpi_value':primary['value'],'secondary_kpis':resolved['secondary'],'channel_contribution':chcon['value'],'campaign_contribution':campcon['value'],'classification':classify_content_performance(eff['score'],sufficient_data=ev['quality']['sufficient']),'trend':trend,'consistency':consistency,'longevity':longevity,'historical_baseline':hist.get('baseline_value'),'relative_position':rel,'content_attributes':attributes,'data_quality':ev['quality'],'score_breakdown':eff,'calculated_at':calculated_at or datetime.now(timezone.utc).isoformat()}
            saved=self.content_store.append_snapshot(snap); self.content_store.append_comparison({**hist,'campaign_id':str(cid),'channel':channel,'content_ref':ref,'content_version':version,'source_type':ev['source_type'],'metric_definition_version':provisional['metric_definition_version'],'analysis_version':CONTENT_INTELLIGENCE_VERSION}); self.content_store.append_audit(cid,channel,ref,version,'CONTENT_BASELINE_CALCULATED',{'status':hist['status'],'sample_size':hist.get('sample_size',0)}); self.content_store.set_content_state(cid,channel,ref,version,'AVAILABLE'); self.content_store.append_audit(cid,channel,ref,version,'CONTENT_ANALYSIS_COMPLETED',{'snapshot_id':saved['snapshot_id']}); return self.get_campaign_content(cid,ref)
        except Exception as exc:
            self.content_store.set_content_state(cid,channel,ref,version,'FAILED',last_error=str(exc)); self.content_store.append_audit(cid,channel,ref,version,'CONTENT_ANALYSIS_FAILED',{'error_code':type(exc).__name__}); raise
    def reanalyze_content(self,cid,channel,ref,version='v1',*,calculated_at=None):return self.analyze_content(cid,channel,ref,version,calculated_at=calculated_at)
    def analyze_campaign_contents(self,cid,*,calculated_at=None):
        self._campaign(cid); items=[]
        for channel,ref in self._content_refs(cid):
            try:items.append({'content_ref':ref,'channel':channel,'ok':True,'result':self.analyze_content(cid,channel,ref,'v1',calculated_at=calculated_at)})
            except Exception as exc:items.append({'content_ref':ref,'channel':channel,'ok':False,'error':type(exc).__name__})
        return {'campaign_id':str(cid),'state':derive_content_aggregate_state(self.content_store.list_content_states(cid)),'items':items,'performance_mode':'SIMULATED','disclaimer':DISCLAIMER,'external_delivery':'NO_EXTERNAL_DELIVERY'}
    def get_campaign_contents(self,cid):return {'campaign_id':str(cid),'state':derive_content_aggregate_state(self.content_store.list_content_states(cid)),'items':self.content_store.list_snapshots(cid),'performance_mode':'SIMULATED','disclaimer':DISCLAIMER}
    def get_campaign_content(self,cid,ref):return {'campaign_id':str(cid),'content_ref':ref,'snapshot':self.content_store.latest_snapshot(cid,ref),'performance_mode':'SIMULATED','disclaimer':DISCLAIMER,'baseline_label':'SIMULATED INTERNAL CONTENT BASELINE'}
    def get_content_trend(self,cid,ref):
        s=self.content_store.latest_snapshot(cid,ref); return {'campaign_id':str(cid),'content_ref':ref,'trend':s.get('trend') if s else 'INSUFFICIENT_DATA','performance_mode':'SIMULATED','disclaimer':DISCLAIMER}
    def get_content_comparison(self,cid,ref):return {'campaign_id':str(cid),'content_ref':ref,'items':self.content_store.list_comparisons(cid,ref),'baseline_label':'SIMULATED INTERNAL CONTENT BASELINE','performance_mode':'SIMULATED','disclaimer':DISCLAIMER}
    def get_content_overview(self):
        snaps=self.content_store.list_snapshots(); return {'analyzed_contents':len(snaps),'items':snaps,'performance_mode':'SIMULATED','disclaimer':DISCLAIMER,'baseline_label':'SIMULATED INTERNAL CONTENT BASELINE'}
