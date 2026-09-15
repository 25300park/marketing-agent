# -*- coding: utf-8 -*-
from __future__ import annotations
import math
from datetime import datetime,timezone
from statistics import mean
from campaign_performance_service import resolve_goal_type,calculate_trend
from src.foundations.lead_conversion_contracts import *
from lead_conversion_comparator import historical_funnel_median,classify_funnel_relative_position,detect_funnel_bottleneck

DISCLAIMER='NOT REAL CUSTOMER CONVERSION DATA'

def _finite(v):
    if v is None:return None
    try:
        x=float(v); return x if math.isfinite(x) else None
    except (TypeError,ValueError):return None

def _ratio(n,d):
    n=_finite(n); d=_finite(d)
    if n is None or d is None or d<=0:return {'value':None,'state':'NOT_AVAILABLE'}
    return {'value':max(0.0,n/d),'state':'AVAILABLE'}

def calculate_stage_rates(counts):
    pairs=(('inquiry_to_lead','inquiries','leads'),('lead_to_qualified','leads','qualified_leads'),('qualified_to_appointment','qualified_leads','appointments'),('appointment_to_conversion','appointments','conversions'))
    return {name:_ratio(counts.get(nxt),counts.get(cur)) for name,cur,nxt in pairs}

def calculate_end_to_end_rates(counts):
    return {
        'inquiry_to_conversion':_ratio(counts.get('conversions'),counts.get('inquiries')),
        'lead_to_conversion':_ratio(counts.get('conversions'),counts.get('leads')),
        'qualified_to_conversion':_ratio(counts.get('conversions'),counts.get('qualified_leads')),
    }

def calculate_dropoff(counts):
    pairs=(('inquiry_to_lead','inquiries','leads'),('lead_to_qualified','leads','qualified_leads'),('qualified_to_appointment','qualified_leads','appointments'),('appointment_to_conversion','appointments','conversions'))
    out={}
    for name,cur,nxt in pairs:
        a=_finite(counts.get(cur)); b=_finite(counts.get(nxt))
        if a is None or b is None or a<=0:out[name]={'count':None,'rate':None,'state':'NOT_AVAILABLE'}
        else:
            cnt=max(0.0,a-b); out[name]={'count':cnt,'rate':cnt/a,'state':'AVAILABLE'}
    return out

def calculate_conversion_share(scope_conversions,parent_conversions):return _ratio(scope_conversions,parent_conversions)
def calculate_qualified_lead_rate(counts):return _ratio(counts.get('qualified_leads'),counts.get('leads'))
def calculate_appointment_progression(counts):return _ratio(counts.get('appointments'),counts.get('qualified_leads'))

def resolve_funnel_goal_role(goal_type):
    g=str(goal_type or '').upper()
    if g in {'LEAD_GENERATION','CONVERSION'}:return 'PRIMARY_INTELLIGENCE'
    if g=='TRAFFIC':return 'DOWNSTREAM_REFERENCE'
    if g in {'AWARENESS','ENGAGEMENT'}:return 'REFERENCE_ONLY'
    raise ValueError('GOAL_TYPE_INVALID')

def _component_score(rate_items):
    vals=[]
    for item in rate_items:
        v=item.get('value') if isinstance(item,dict) else item
        if v is not None:vals.append(max(0.0,min(100.0,float(v)*100)))
    return mean(vals) if vals else None

def calculate_funnel_health(*,stage_rates,end_to_end_rates,historical_relative_position=None,data_quality=None,analysis_version=LEAD_CONVERSION_INTELLIGENCE_VERSION):
    if analysis_version!=LEAD_CONVERSION_INTELLIGENCE_VERSION:raise ValueError('LEAD_CONVERSION_INTELLIGENCE_VERSION_UNSUPPORTED')
    hist_map={'ABOVE_BASELINE':100.0,'NEAR_BASELINE':75.0,'BELOW_BASELINE':40.0}
    q=(data_quality or {}).get('score')
    if q is None and (data_quality or {}).get('valid_ratio') is not None:q=float(data_quality['valid_ratio'])*100
    vals={
        'stage_conversion_quality':_component_score(list((stage_rates or {}).values())),
        'end_to_end_conversion':_component_score(list((end_to_end_rates or {}).values())),
        'historical_relative_position':hist_map.get(historical_relative_position),
        'data_quality':_finite(q),
    }
    avail={k:max(0.0,min(100.0,v)) for k,v in vals.items() if v is not None}; total=sum(HEALTH_WEIGHTS[k] for k in avail)
    if not avail or total<=0:return {'score':None,'breakdown':{},'normalized_weights':{},'unavailable_components':list(vals),'analysis_version':analysis_version}
    weights={k:HEALTH_WEIGHTS[k]/total for k in avail}; score=sum(avail[k]*weights[k] for k in avail)
    return {'score':round(score,4),'breakdown':{k:round(avail[k]*weights[k],4) for k in avail},'raw_component_scores':avail,'normalized_weights':weights,'unavailable_components':[k for k,v in vals.items() if v is None],'analysis_version':analysis_version}

def classify_funnel_health(score,*,sufficient_data=True):
    s=_finite(score)
    if not sufficient_data or s is None:return 'INSUFFICIENT_DATA'
    if s>=85:return 'STRONG'
    if s>=70:return 'HEALTHY'
    if s>=50:return 'WATCH'
    return 'WEAK'

def derive_funnel_aggregate_state(states):
    vals=[str((x or {}).get('state','NOT_READY')).upper() for x in states]
    if not vals or all(x=='NOT_READY' for x in vals):return 'NOT_READY'
    if any(x=='ANALYZING' for x in vals):return 'ANALYZING'
    av=sum(x=='AVAILABLE' for x in vals); fail=sum(x=='FAILED' for x in vals); ready=sum(x=='READY' for x in vals)
    if av==len(vals):return 'AVAILABLE'
    if av>0 and fail>0:return 'PARTIAL'
    if av==0 and fail>0 and ready==0:return 'FAILED'
    return 'READY'

class LeadConversionService:
    def __init__(self,base_store,metric_store,performance_store,channel_store,content_store,funnel_store,campaign_store=None):
        self.base_store=base_store; self.metric_store=metric_store; self.performance_store=performance_store; self.channel_store=channel_store; self.content_store=content_store; self.funnel_store=funnel_store; self.campaign_store=campaign_store or base_store
    def _campaign(self,cid):
        c=self.base_store.get_campaign(cid) if hasattr(self.base_store,'get_campaign') else None
        if c is None:raise ValueError('CAMPAIGN_NOT_FOUND')
        return c
    def _brief(self,cid):
        try:
            with self.base_store._connect() as c:r=c.execute('SELECT * FROM marketing_campaign_briefs WHERE campaign_id=? ORDER BY version DESC LIMIT 1',(str(cid),)).fetchone()
            return dict(r) if r else {}
        except Exception:return {}
    def _events(self,cid,scope_type,scope_ref=None):
        scope=validate_scope_type(scope_type)
        if scope=='CAMPAIGN':return self.metric_store.list_metric_events(campaign_id=cid)
        if scope=='CHANNEL':return self.metric_store.list_metric_events(campaign_id=cid,channel=scope_ref)
        # CONTENT scope_ref may be content_ref or CHANNEL|content_ref
        ref=str(scope_ref or ''); channel=None
        if '|' in ref:channel,ref=ref.split('|',1)
        return self.metric_store.list_metric_events(campaign_id=cid,channel=channel,content_ref=ref)
    def resolve_funnel_counts(self,*,campaign_id,scope_type,scope_ref=None):
        events=self._events(campaign_id,scope_type,scope_ref)
        if not events:return {'status':'NOT_READY'}
        counts={m:0.0 for m in STAGE_METRICS.values()}
        for e in events:
            if e.get('metric_type') in counts:counts[e['metric_type']]+=float(e.get('metric_value') or 0)
        relevant=[e for e in events if e.get('metric_type') in counts]
        quality=(sum(e.get('quality')=='VALID' for e in relevant)/len(relevant)) if relevant else 0.0
        return {'status':'AVAILABLE',**counts,'source_type':str(events[0].get('source_type') or 'SIMULATED'),'metric_definition_version':'v1','data_quality':{'valid_ratio':quality,'sufficient':bool(relevant) and quality>0}}
    def _daily_rate(self,cid,scope_type,scope_ref,rate_name):
        by={}
        for e in self._events(cid,scope_type,scope_ref):
            day=str(e.get('occurred_at'))[:10]; by.setdefault(day,{})[e['metric_type']]=by.setdefault(day,{}).get(e['metric_type'],0)+float(e.get('metric_value') or 0)
        return [(calculate_stage_rates(x).get(rate_name) or {}).get('value') for _,x in sorted(by.items())]
    def _scope_meta(self,scope_type,scope_ref):
        st=validate_scope_type(scope_type); ref=str(scope_ref or st); out={'scope_type':st,'scope_ref':ref,'channel':'','content_type':''}
        if st=='CHANNEL':out['channel']=ref.upper()
        elif st=='CONTENT':
            if '|' in ref:out['channel']=ref.split('|',1)[0].upper()
            out['content_type']='UNKNOWN'
        return out
    def _eligible(self,cid,scope_type,scope_ref):
        if self.metric_store.get_state(cid).get('state')!='AVAILABLE' or self.performance_store.get_state(cid).get('state')!='AVAILABLE':return False,'UPSTREAM_NOT_AVAILABLE'
        st=validate_scope_type(scope_type)
        if st=='CHANNEL' and self.channel_store.get_channel_state(cid,str(scope_ref).upper()).get('state')!='AVAILABLE':return False,'CHANNEL_NOT_AVAILABLE'
        if st=='CONTENT':
            ref=str(scope_ref); channel=''; content_ref=ref
            if '|' in ref:channel,content_ref=ref.split('|',1)
            states=[x for x in self.content_store.list_content_states(cid) if x.get('content_ref')==content_ref and (not channel or x.get('channel')==channel.upper()) and x.get('state')=='AVAILABLE']
            if not states:return False,'CONTENT_NOT_AVAILABLE'
        return True,''
    def analyze_scope(self,cid,scope_type,scope_ref=None,*,calculated_at=None):
        campaign=self._campaign(cid); meta=self._scope_meta(scope_type,scope_ref); ref=meta['scope_ref']; eligible,reason=self._eligible(cid,scope_type,ref)
        if not eligible:self.funnel_store.set_scope_state(cid,scope_type,ref,'NOT_READY');raise ValueError(reason)
        evidence=self.resolve_funnel_counts(campaign_id=cid,scope_type=scope_type,scope_ref=ref)
        if evidence.get('status')!='AVAILABLE':self.funnel_store.set_scope_state(cid,scope_type,ref,'NOT_READY');raise ValueError('FUNNEL_EVIDENCE_REQUIRED')
        self.funnel_store.set_scope_state(cid,scope_type,ref,'ANALYZING'); self.funnel_store.append_audit(cid,scope_type,ref,'FUNNEL_ANALYSIS_STARTED',{'analysis_version':LEAD_CONVERSION_INTELLIGENCE_VERSION})
        try:
            goal=resolve_goal_type(campaign,self._brief(cid)); counts={k:evidence.get(k) for k in STAGE_METRICS.values()}; stage=calculate_stage_rates(counts); e2e=calculate_end_to_end_rates(counts); drop=calculate_dropoff(counts)
            provisional={**meta,'campaign_id':str(cid),'goal_type':goal,'source_type':evidence['source_type'],'metric_definition_version':evidence['metric_definition_version'],'analysis_version':LEAD_CONVERSION_INTELLIGENCE_VERSION,'funnel_health_score':None}
            hist=historical_funnel_median(provisional,self.funnel_store.list_snapshots()); bottleneck=detect_funnel_bottleneck(stage,hist)
            # use average available stage rate as pre-score current reference for relative baseline if health baseline is unavailable
            current_ref=_component_score(list(stage.values())); rel=classify_funnel_relative_position(current_ref,hist.get('baseline_value'))
            health=calculate_funnel_health(stage_rates=stage,end_to_end_rates=e2e,historical_relative_position=rel,data_quality=evidence['data_quality'])
            # after health exists, historical baseline remains a score baseline for display; initial runs may be insufficient
            trend=calculate_trend(self._daily_rate(cid,scope_type,ref,'lead_to_qualified'))
            snap={**provisional,**counts,'stage_rates':stage,'end_to_end_rates':e2e,'dropoff':drop,'bottleneck_stage':bottleneck.get('stage'),'bottleneck_state':bottleneck.get('state'),'funnel_health_score':health.get('score'),'classification':classify_funnel_health(health.get('score'),sufficient_data=evidence['data_quality']['sufficient']),'trend':trend,'historical_baseline':hist.get('baseline_value'),'relative_position':rel,'data_quality':evidence['data_quality'],'score_breakdown':health,'calculated_at':calculated_at or datetime.now(timezone.utc).isoformat()}
            saved=self.funnel_store.append_snapshot(snap); self.funnel_store.append_comparison({**hist,'campaign_id':str(cid),'scope_type':scope_type,'scope_ref':ref,'current_value':health.get('score'),'analysis_version':LEAD_CONVERSION_INTELLIGENCE_VERSION}); self.funnel_store.append_audit(cid,scope_type,ref,'FUNNEL_BASELINE_CALCULATED',{'status':hist.get('status'),'sample_size':hist.get('sample_size',0)})
            if bottleneck.get('state')=='BOTTLENECK':self.funnel_store.append_audit(cid,scope_type,ref,'FUNNEL_BOTTLENECK_DETECTED',{'stage':bottleneck.get('stage')})
            self.funnel_store.set_scope_state(cid,scope_type,ref,'AVAILABLE');self.funnel_store.append_audit(cid,scope_type,ref,'FUNNEL_ANALYSIS_COMPLETED',{'snapshot_id':saved['snapshot_id']});return self.get_scope(cid,scope_type,ref)
        except Exception as exc:
            self.funnel_store.set_scope_state(cid,scope_type,ref,'FAILED',last_error=str(exc));self.funnel_store.append_audit(cid,scope_type,ref,'FUNNEL_ANALYSIS_FAILED',{'error_code':type(exc).__name__});raise
    def analyze_campaign_funnel(self,cid,*,calculated_at=None):return self.analyze_scope(cid,'CAMPAIGN','CAMPAIGN',calculated_at=calculated_at)
    def analyze_channel_funnel(self,cid,channel,*,calculated_at=None):return self.analyze_scope(cid,'CHANNEL',str(channel).upper(),calculated_at=calculated_at)
    def analyze_content_funnel(self,cid,channel,content_ref,content_version=None,*,calculated_at=None):return self.analyze_scope(cid,'CONTENT',f'{str(channel).upper()}|{content_ref}',calculated_at=calculated_at)
    def analyze_campaign_funnel_scopes(self,cid,*,calculated_at=None):
        self._campaign(cid); items=[]
        for st,ref in [('CAMPAIGN','CAMPAIGN')]:
            try:items.append({'scope_type':st,'scope_ref':ref,'ok':True,'result':self.analyze_scope(cid,st,ref,calculated_at=calculated_at)})
            except Exception as exc:items.append({'scope_type':st,'scope_ref':ref,'ok':False,'error':type(exc).__name__})
        for chstate in self.channel_store.list_channel_states(cid):
            if chstate.get('state')!='AVAILABLE':continue
            ch=chstate['channel']
            try:items.append({'scope_type':'CHANNEL','scope_ref':ch,'ok':True,'result':self.analyze_channel_funnel(cid,ch,calculated_at=calculated_at)})
            except Exception as exc:items.append({'scope_type':'CHANNEL','scope_ref':ch,'ok':False,'error':type(exc).__name__})
        for cs in self.content_store.list_content_states(cid):
            if cs.get('state')!='AVAILABLE':continue
            ref=f"{cs['channel']}|{cs['content_ref']}"
            try:items.append({'scope_type':'CONTENT','scope_ref':ref,'ok':True,'result':self.analyze_scope(cid,'CONTENT',ref,calculated_at=calculated_at)})
            except Exception as exc:items.append({'scope_type':'CONTENT','scope_ref':ref,'ok':False,'error':type(exc).__name__})
        return {'campaign_id':str(cid),'state':derive_funnel_aggregate_state(self.funnel_store.list_scope_states(cid)),'items':items,'performance_mode':'SIMULATED','disclaimer':DISCLAIMER,'external_delivery':'NO_EXTERNAL_DELIVERY'}
    def get_scope(self,cid,scope_type,scope_ref):return {'campaign_id':str(cid),'scope_type':validate_scope_type(scope_type),'scope_ref':str(scope_ref),'state':self.funnel_store.get_scope_state(cid,scope_type,scope_ref),'snapshot':self.funnel_store.latest_snapshot(cid,scope_type,scope_ref),'performance_mode':'SIMULATED','disclaimer':DISCLAIMER,'baseline_label':'SIMULATED INTERNAL FUNNEL BASELINE'}
    def get_campaign_funnel(self,cid):return self.get_scope(cid,'CAMPAIGN','CAMPAIGN')
    def get_campaign_funnel_channels(self,cid):return {'campaign_id':str(cid),'items':[x for x in self.funnel_store.list_snapshots(cid,'CHANNEL')],'performance_mode':'SIMULATED','disclaimer':DISCLAIMER}
    def get_campaign_channel_funnel(self,cid,channel):return self.get_scope(cid,'CHANNEL',str(channel).upper())
    def get_campaign_content_funnel(self,cid,content_ref):
        items=[x for x in self.funnel_store.list_snapshots(cid,'CONTENT') if str(x.get('scope_ref','')).endswith('|'+str(content_ref))]
        return {'campaign_id':str(cid),'content_ref':content_ref,'snapshot':items[-1] if items else None,'performance_mode':'SIMULATED','disclaimer':DISCLAIMER}
    def get_campaign_funnel_comparison(self,cid):return {'campaign_id':str(cid),'items':self.funnel_store.list_comparisons(cid),'baseline_label':'SIMULATED INTERNAL FUNNEL BASELINE','performance_mode':'SIMULATED','disclaimer':DISCLAIMER}
    def get_funnel_overview(self):return {'items':self.funnel_store.list_snapshots(),'performance_mode':'SIMULATED','disclaimer':DISCLAIMER,'baseline_label':'SIMULATED INTERNAL FUNNEL BASELINE'}
