# -*- coding: utf-8 -*-
from __future__ import annotations
import math
from statistics import mean
from campaign_performance_service import resolve_goal_type,calculate_trend
from src.foundations.cost_roi_contracts import *
from cost_roi_comparator import historical_cost_roi_median,build_relative_positions

DISCLAIMER='NOT REAL ADVERTISING SPEND OR REVENUE'
BASELINE_LABEL='SIMULATED INTERNAL COST BASELINE'


def _finite(v):
    if v is None:return None
    try:
        x=float(v);return x if math.isfinite(x) else None
    except (TypeError,ValueError):return None

def _ratio(n,d):
    n=_finite(n);d=_finite(d)
    if n is None or d is None or d<=0:return {'value':None,'state':'NOT_AVAILABLE'}
    return {'value':n/d,'state':'AVAILABLE'}

def normalize_currency_code(value):
    v=str(value or '').strip().upper()
    return v if v else 'UNSPECIFIED'

def calculate_upper_funnel_cost_kpis(evidence):
    spend=evidence.get('spend')
    cpm=_ratio(spend,evidence.get('impressions'))
    if cpm['value'] is not None:cpm={**cpm,'value':cpm['value']*1000.0}
    return {'cpm':cpm,'cost_per_engagement':_ratio(spend,evidence.get('engagements')),'cpc':_ratio(spend,evidence.get('clicks'))}

def calculate_lower_funnel_cost_kpis(evidence):
    spend=evidence.get('spend')
    return {
        'cpl':_ratio(spend,evidence.get('leads')),
        'cpql':_ratio(spend,evidence.get('qualified_leads')),
        'cost_per_appointment':_ratio(spend,evidence.get('appointments')),
        'cpa':_ratio(spend,evidence.get('conversions')),
    }

def calculate_return_kpis(evidence):
    spend=_finite(evidence.get('spend'));revenue=_finite(evidence.get('revenue'))
    roas=_ratio(revenue,spend)
    roi={'value':None,'state':'NOT_AVAILABLE'} if spend is None or spend<=0 or revenue is None else {'value':(revenue-spend)/spend,'state':'AVAILABLE'}
    less={'value':None,'state':'NOT_AVAILABLE'} if spend is None or revenue is None else {'value':revenue-spend,'state':'AVAILABLE'}
    return {'roas':roas,'marketing_roi':roi,'revenue_less_marketing_spend':less}

def classify_marketing_spend_break_even(roas):
    v=roas.get('value') if isinstance(roas,dict) else roas;v=_finite(v)
    if v is None:return 'NOT_AVAILABLE'
    if abs(v-1.0)<1e-9:return 'AT_MARKETING_SPEND_BREAK_EVEN'
    return 'ABOVE_MARKETING_SPEND_BREAK_EVEN' if v>1 else 'BELOW_MARKETING_SPEND_BREAK_EVEN'

def resolve_goal_cost_kpis(goal_type):
    g=str(goal_type or '').upper()
    if g not in GOAL_COST_KPIS:raise ValueError('GOAL_TYPE_INVALID')
    return GOAL_COST_KPIS[g]

def calculate_scope_shares(*,scope_spend,parent_spend,scope_revenue,parent_revenue,scope_conversions,parent_conversions):
    return {'spend_share':_ratio(scope_spend,parent_spend),'revenue_share':_ratio(scope_revenue,parent_revenue),'conversion_share':_ratio(scope_conversions,parent_conversions)}

def calculate_efficiency_deltas(shares):
    def value(name):
        x=shares.get(name);return x.get('value') if isinstance(x,dict) else x
    ss=value('spend_share');cs=value('conversion_share');rs=value('revenue_share')
    return {
        'conversion_efficiency_delta':None if ss is None or cs is None else cs-ss,
        'revenue_efficiency_delta':None if ss is None or rs is None else rs-ss,
    }

def _relative_score(positions,names):
    m={'BETTER_THAN_BASELINE':100.0,'NEAR_BASELINE':75.0,'WORSE_THAN_BASELINE':40.0}
    vals=[m[positions[n]] for n in names if positions.get(n) in m]
    return mean(vals) if vals else None

def calculate_cost_efficiency_score(*,goal_type,kpis,relative_positions,data_quality=None,analysis_version=COST_ROI_INTELLIGENCE_VERSION):
    if analysis_version!=COST_ROI_INTELLIGENCE_VERSION:raise ValueError('COST_ROI_INTELLIGENCE_VERSION_UNSUPPORTED')
    mapping=resolve_goal_cost_kpis(goal_type);primary=list(mapping['primary']);available_primary=[n for n in primary if (kpis.get(n) or {}).get('value') is not None]
    q=(data_quality or {}).get('score')
    if q is None and (data_quality or {}).get('valid_ratio') is not None:q=float(data_quality['valid_ratio'])*100.0
    vals={
        'cost_efficiency':_relative_score(relative_positions,LOWER_IS_BETTER),
        'return_efficiency':_relative_score(relative_positions,HIGHER_IS_BETTER),
        'goal_alignment':(100.0*len(available_primary)/len(primary)) if primary else None,
        'historical_position':_relative_score(relative_positions,ALL_ECONOMIC_METRICS),
        'data_quality':_finite(q),
    }
    avail={k:max(0.0,min(100.0,v)) for k,v in vals.items() if v is not None};total=sum(SCORE_WEIGHTS[k] for k in avail)
    if not avail or total<=0:return {'score':None,'breakdown':{},'normalized_weights':{},'raw_component_scores':{},'unavailable_components':list(vals),'analysis_version':analysis_version}
    weights={k:SCORE_WEIGHTS[k]/total for k in avail};score=sum(avail[k]*weights[k] for k in avail)
    return {'score':round(score,4),'breakdown':{k:round(avail[k]*weights[k],4) for k in avail},'normalized_weights':weights,'raw_component_scores':avail,'unavailable_components':[k for k,v in vals.items() if v is None],'analysis_version':analysis_version}

def classify_cost_efficiency(score,*,sufficient_data=True):
    s=_finite(score)
    if not sufficient_data or s is None:return 'INSUFFICIENT_DATA'
    if s>=85:return 'EXCELLENT'
    if s>=70:return 'EFFICIENT'
    if s>=50:return 'WATCH'
    return 'INEFFICIENT'

def calculate_directional_trend(values,metric_name):
    direction=metric_direction(metric_name);vals=[_finite(v) for v in values];vals=[x for x in vals if x is not None]
    if direction=='LOWER_IS_BETTER':vals=[-x for x in vals]
    return calculate_trend(vals)

def derive_cost_roi_aggregate_state(states):
    vals=[str((x or {}).get('state','NOT_READY')).upper() for x in states]
    if not vals or all(x=='NOT_READY' for x in vals):return 'NOT_READY'
    if any(x=='ANALYZING' for x in vals):return 'ANALYZING'
    av=sum(x=='AVAILABLE' for x in vals);fail=sum(x=='FAILED' for x in vals);ready=sum(x=='READY' for x in vals);nr=sum(x=='NOT_READY' for x in vals)
    if av==len(vals):return 'AVAILABLE'
    if av>0 and (fail>0 or nr>0 or ready>0):return 'PARTIAL'
    if av==0 and fail>0 and ready==0:return 'FAILED'
    return 'READY'

class CostROIService:
    def __init__(self,base_store,metric_store,performance_store,channel_store,content_store,funnel_store,cost_store,campaign_store=None):
        self.base_store=base_store;self.metric_store=metric_store;self.performance_store=performance_store;self.channel_store=channel_store;self.content_store=content_store;self.funnel_store=funnel_store;self.cost_store=cost_store;self.campaign_store=campaign_store or base_store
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
        ref=str(scope_ref or '');channel=None
        if '|' in ref:channel,ref=ref.split('|',1)
        return self.metric_store.list_metric_events(campaign_id=cid,channel=channel,content_ref=ref)
    def resolve_cost_roi_evidence(self,*,campaign_id,scope_type,scope_ref=None):
        events=self._events(campaign_id,scope_type,scope_ref)
        if not events:return {'status':'NOT_READY'}
        metrics={m:0.0 for m in ('spend','revenue','impressions','engagements','clicks','leads','qualified_leads','appointments','conversions')};seen=set()
        relevant=[]
        for e in events:
            mt=e.get('metric_type')
            if mt in metrics:metrics[mt]+=float(e.get('metric_value') or 0);seen.add(mt);relevant.append(e)
        if 'spend' not in seen:return {'status':'NOT_READY','reason':'SPEND_EVIDENCE_MISSING'}
        quality=(sum(e.get('quality')=='VALID' for e in relevant)/len(relevant)) if relevant else 0.0
        currency=normalize_currency_code(next((e.get('currency_code') for e in events if e.get('currency_code')),None))
        return {'status':'AVAILABLE',**metrics,'currency_code':currency,'source_type':str(events[0].get('source_type') or 'SIMULATED'),'metric_definition_version':'v1','data_quality':{'valid_ratio':quality,'sufficient':bool(relevant) and quality>0}}
    def _scope_meta(self,scope_type,scope_ref):
        st=validate_scope_type(scope_type);ref=str(scope_ref or st);out={'scope_type':st,'scope_ref':ref,'channel':'','content_type':''}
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
            ref=str(scope_ref);channel='';content_ref=ref
            if '|' in ref:channel,content_ref=ref.split('|',1)
            states=[x for x in self.content_store.list_content_states(cid) if x.get('content_ref')==content_ref and (not channel or x.get('channel')==channel.upper()) and x.get('state')=='AVAILABLE']
            if not states:return False,'CONTENT_NOT_AVAILABLE'
        return True,''
    def _history(self,current):return self.cost_store.list_snapshots()
    def _daily_metric(self,cid,scope_type,scope_ref,metric_name):
        by={}
        for e in self._events(cid,scope_type,scope_ref):
            day=str(e.get('occurred_at'))[:10];by.setdefault(day,{})[e['metric_type']]=by.setdefault(day,{}).get(e['metric_type'],0)+float(e.get('metric_value') or 0)
        vals=[]
        for _,ev in sorted(by.items()):
            upper=calculate_upper_funnel_cost_kpis(ev);lower=calculate_lower_funnel_cost_kpis(ev);ret=calculate_return_kpis(ev);item={**upper,**lower,**ret}.get(metric_name);vals.append(item.get('value') if item else None)
        return vals
    def analyze_scope(self,cid,scope_type,scope_ref=None,*,calculated_at=None,parent_evidence=None):
        campaign=self._campaign(cid);meta=self._scope_meta(scope_type,scope_ref);ref=meta['scope_ref'];eligible,reason=self._eligible(cid,scope_type,ref)
        if not eligible:self.cost_store.set_scope_state(cid,scope_type,ref,'NOT_READY');raise ValueError(reason)
        ev=self.resolve_cost_roi_evidence(campaign_id=cid,scope_type=scope_type,scope_ref=ref)
        if ev.get('status')!='AVAILABLE':self.cost_store.set_scope_state(cid,scope_type,ref,'NOT_READY');raise ValueError(ev.get('reason') or 'COST_EVIDENCE_NOT_AVAILABLE')
        goal=resolve_goal_type(campaign,self._brief(cid));self.cost_store.set_scope_state(cid,scope_type,ref,'ANALYZING');self.cost_store.append_audit(cid,scope_type,ref,'COST_ROI_ANALYSIS_STARTED',{})
        kpis={**calculate_upper_funnel_cost_kpis(ev),**calculate_lower_funnel_cost_kpis(ev),**calculate_return_kpis(ev)}
        current={**meta,'campaign_id':str(cid),'goal_type':goal,'source_type':ev['source_type'],'currency_code':ev['currency_code'],'metric_definition_version':ev['metric_definition_version'],'analysis_version':COST_ROI_INTELLIGENCE_VERSION}
        current.update({k:(v.get('value') if isinstance(v,dict) else v) for k,v in kpis.items()})
        baseline=historical_cost_roi_median(current,self._history(current));relative=build_relative_positions(current,baseline)
        self.cost_store.append_audit(cid,scope_type,ref,'COST_ROI_BASELINE_CALCULATED',{'status':baseline.get('status'),'sample_size':baseline.get('sample_size',0)})
        parent=parent_evidence or ev;shares=calculate_scope_shares(scope_spend=ev.get('spend'),parent_spend=parent.get('spend'),scope_revenue=ev.get('revenue'),parent_revenue=parent.get('revenue'),scope_conversions=ev.get('conversions'),parent_conversions=parent.get('conversions'));deltas=calculate_efficiency_deltas(shares)
        score=calculate_cost_efficiency_score(goal_type=goal,kpis=kpis,relative_positions=relative,data_quality=ev.get('data_quality'))
        sufficient=bool(ev.get('data_quality',{}).get('sufficient'));classification=classify_cost_efficiency(score.get('score'),sufficient_data=sufficient)
        primary=resolve_goal_cost_kpis(goal)['primary'][0];trend=calculate_directional_trend(self._daily_metric(cid,scope_type,ref,primary),primary)
        break_even=classify_marketing_spend_break_even(kpis['roas'])
        snap={**current,'spend':ev.get('spend'),'revenue':ev.get('revenue'),'kpis':kpis,'shares':shares,'efficiency_deltas':deltas,'break_even_state':break_even,'cost_efficiency_score':score.get('score'),'classification':classification,'trend':trend,'historical_baseline':baseline,'relative_positions':relative,'data_quality':ev.get('data_quality'),'score_breakdown':score,'calculated_at':calculated_at}
        saved=self.cost_store.append_snapshot(snap);self.cost_store.append_comparison({'campaign_id':cid,'scope_type':scope_type,'scope_ref':ref,'status':baseline.get('status'),'baseline':baseline,'relative_positions':relative,'sample_size':baseline.get('sample_size',0),'analysis_version':COST_ROI_INTELLIGENCE_VERSION})
        if classification in {'WATCH','INEFFICIENT'}:self.cost_store.append_audit(cid,scope_type,ref,'COST_EFFICIENCY_WATCH_DETECTED',{'classification':classification})
        if break_even!='NOT_AVAILABLE':self.cost_store.append_audit(cid,scope_type,ref,'MARKETING_SPEND_BREAK_EVEN_DETECTED',{'state':break_even})
        self.cost_store.set_scope_state(cid,scope_type,ref,'AVAILABLE');self.cost_store.append_audit(cid,scope_type,ref,'COST_ROI_ANALYSIS_COMPLETED',{'snapshot_id':saved['snapshot_id']});return saved
    def analyze_campaign_cost_roi(self,cid,*,calculated_at=None):return self.analyze_scope(cid,'CAMPAIGN','CAMPAIGN',calculated_at=calculated_at)
    def analyze_channel_cost_roi(self,cid,channel,*,calculated_at=None,parent_evidence=None):return self.analyze_scope(cid,'CHANNEL',str(channel).upper(),calculated_at=calculated_at,parent_evidence=parent_evidence)
    def analyze_content_cost_roi(self,cid,channel,content_ref,content_version=None,*,calculated_at=None,parent_evidence=None):return self.analyze_scope(cid,'CONTENT',f'{str(channel).upper()}|{content_ref}',calculated_at=calculated_at,parent_evidence=parent_evidence)
    def analyze_campaign_cost_roi_scopes(self,cid,*,calculated_at=None):
        parent=self.resolve_cost_roi_evidence(campaign_id=cid,scope_type='CAMPAIGN',scope_ref='CAMPAIGN');states=[];items=[]
        try:items.append(self.analyze_campaign_cost_roi(cid,calculated_at=calculated_at));states.append({'state':'AVAILABLE'})
        except Exception as exc:states.append({'state':'FAILED'});self.cost_store.append_audit(cid,'CAMPAIGN','CAMPAIGN','COST_ROI_ANALYSIS_FAILED',{'error':type(exc).__name__})
        for ch in ('WORDPRESS','FACEBOOK','INSTAGRAM','TELEGRAM','YOUTUBE','TIKTOK'):
            try:items.append(self.analyze_channel_cost_roi(cid,ch,calculated_at=calculated_at,parent_evidence=parent));states.append({'state':'AVAILABLE'})
            except Exception:states.append({'state':'NOT_READY'})
        content_states=self.content_store.list_content_states(cid)
        for st in content_states:
            if st.get('state')!='AVAILABLE':continue
            try:items.append(self.analyze_content_cost_roi(cid,st.get('channel'),st.get('content_ref'),st.get('content_version'),calculated_at=calculated_at,parent_evidence=parent));states.append({'state':'AVAILABLE'})
            except Exception:states.append({'state':'NOT_READY'})
        return {'campaign_id':str(cid),'state':derive_cost_roi_aggregate_state(states),'items':items,'performance_mode':'SIMULATED','disclaimer':DISCLAIMER}
    def get_scope(self,cid,scope_type,scope_ref):return {'campaign_id':str(cid),'state':self.cost_store.get_scope_state(cid,scope_type,scope_ref),'snapshot':self.cost_store.latest_snapshot(cid,scope_type,scope_ref),'performance_mode':'SIMULATED','disclaimer':DISCLAIMER,'baseline_label':BASELINE_LABEL}
    def get_campaign_cost_roi(self,cid):return self.get_scope(cid,'CAMPAIGN','CAMPAIGN')
    def get_campaign_cost_roi_channels(self,cid):return {'campaign_id':str(cid),'items':self.cost_store.list_snapshots(cid,'CHANNEL'),'performance_mode':'SIMULATED','disclaimer':DISCLAIMER}
    def get_campaign_channel_cost_roi(self,cid,channel):return self.get_scope(cid,'CHANNEL',str(channel).upper())
    def get_campaign_content_cost_roi(self,cid,content_ref):
        items=[x for x in self.cost_store.list_snapshots(cid,'CONTENT') if str(x.get('scope_ref','')).endswith('|'+str(content_ref))]
        return {'campaign_id':str(cid),'content_ref':content_ref,'snapshot':items[-1] if items else None,'performance_mode':'SIMULATED','disclaimer':DISCLAIMER}
    def get_campaign_cost_roi_comparison(self,cid):return {'campaign_id':str(cid),'items':self.cost_store.list_comparisons(cid),'baseline_label':BASELINE_LABEL,'performance_mode':'SIMULATED','disclaimer':DISCLAIMER}
    def get_cost_roi_overview(self):return {'items':self.cost_store.list_snapshots(),'performance_mode':'SIMULATED','disclaimer':DISCLAIMER,'baseline_label':BASELINE_LABEL}
