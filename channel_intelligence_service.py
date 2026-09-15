# -*- coding: utf-8 -*-
from __future__ import annotations
import json, math
from datetime import datetime, timezone
from statistics import mean, pstdev
from src.foundations.channel_intelligence_contracts import *
from src.foundations.campaign_performance_contracts import GOAL_KPI_MAPPING
from campaign_performance_service import resolve_goal_type, calculate_trend
from channel_intelligence_comparator import compare_previous_same_channel,historical_channel_median,classify_relative_position

DISCLAIMER='NOT REAL CHANNEL PERFORMANCE'

def _finite(value):
    if value is None: return None
    try:
        v=float(value)
        return v if math.isfinite(v) else None
    except (TypeError,ValueError): return None

def resolve_channel_goal_kpis(*,goal_type,channel_metrics,channel_kpis):
    mapping=GOAL_KPI_MAPPING[str(goal_type).upper()]
    merged={}
    for src in (channel_kpis or {},channel_metrics or {}):
        src=src.get('kpis',src)
        for k,v in src.items():
            if isinstance(v,dict): merged[k]={'value':v.get('value'),'availability':v.get('availability','AVAILABLE')}
            else: merged[k]={'value':v,'availability':'AVAILABLE' if v is not None else 'INSUFFICIENT_DATA'}
    def item(name):
        v=merged.get(name)
        if not v or _finite(v.get('value')) is None: return {'name':name,'value':None,'availability':'INSUFFICIENT_DATA'}
        return {'name':name,'value':float(v['value']),'availability':'AVAILABLE'}
    return {'primary':item(mapping['primary']),'secondary':[item(x) for x in mapping['secondary']]}

def calculate_channel_contribution(channel_primary_value,campaign_primary_value):
    c=_finite(channel_primary_value); t=_finite(campaign_primary_value)
    if c is None or t is None or t<=0: return {'value':None,'state':'INSUFFICIENT_DATA'}
    share=max(0.0,c/t)
    return {'value':share,'state':classify_contribution(share)}

def classify_contribution(share):
    s=_finite(share)
    if s is None: return 'INSUFFICIENT_DATA'
    if s>=CONTRIBUTION_THRESHOLDS['DOMINANT']: return 'DOMINANT'
    if s>=CONTRIBUTION_THRESHOLDS['STRONG']: return 'STRONG'
    if s>=CONTRIBUTION_THRESHOLDS['SUPPORTING']: return 'SUPPORTING'
    return 'LOW'

def _component_score(value):
    v=_finite(value)
    return None if v is None else max(0.0,min(100.0,v))

def calculate_channel_effectiveness(*,primary_component,secondary_components,contribution,data_quality,analysis_version=CHANNEL_INTELLIGENCE_VERSION):
    if analysis_version!=CHANNEL_INTELLIGENCE_VERSION: raise ValueError('CHANNEL_INTELLIGENCE_VERSION_UNSUPPORTED')
    primary=_component_score((primary_component or {}).get('score'))
    sec=[_component_score(x.get('score')) for x in (secondary_components or [])]; sec=[x for x in sec if x is not None]
    contribution_score=None
    if contribution and contribution.get('value') is not None: contribution_score=max(0.0,min(100.0,float(contribution['value'])*100.0))
    quality=None
    if data_quality:
        quality=_component_score(data_quality.get('score'))
        if quality is None and data_quality.get('valid_ratio') is not None: quality=_component_score(float(data_quality['valid_ratio'])*100.0)
    scores={'primary':primary,'secondary':mean(sec) if sec else None,'contribution':contribution_score,'quality':quality}
    available={k:v for k,v in scores.items() if v is not None}; total=sum(EFFECTIVENESS_WEIGHTS[k] for k in available)
    if not available or total<=0: return {'score':None,'analysis_version':analysis_version,'breakdown':{},'normalized_weights':{},'unavailable_components':list(scores)}
    weights={k:EFFECTIVENESS_WEIGHTS[k]/total for k in available}; score=sum(available[k]*weights[k] for k in available)
    return {'score':round(score,4),'analysis_version':analysis_version,'breakdown':{k:round(available[k]*weights[k],4) for k in available},'raw_component_scores':available,'normalized_weights':weights,'unavailable_components':[k for k,v in scores.items() if v is None]}

def calculate_channel_trend(daily_primary_values): return calculate_trend(daily_primary_values)

def calculate_channel_consistency(daily_primary_values,*,analysis_version=CHANNEL_INTELLIGENCE_VERSION):
    if analysis_version!=CHANNEL_INTELLIGENCE_VERSION: raise ValueError('CHANNEL_INTELLIGENCE_VERSION_UNSUPPORTED')
    vals=[_finite(v) for v in daily_primary_values]; vals=[v for v in vals if v is not None]
    if len(vals)<4: return 'INSUFFICIENT_DATA'
    avg=mean(vals)
    if avg==0: return 'CONSISTENT' if max(vals)==0 else 'VOLATILE'
    cv=abs(pstdev(vals)/avg)
    if cv<=CONSISTENCY_CV_THRESHOLDS['CONSISTENT_MAX']: return 'CONSISTENT'
    if cv<=CONSISTENCY_CV_THRESHOLDS['VARIABLE_MAX']: return 'VARIABLE'
    return 'VOLATILE'

def derive_channel_aggregate_state(channel_states):
    states=[str((x or {}).get('state','NOT_READY')).upper() for x in channel_states]
    if not states or all(x=='NOT_READY' for x in states): return 'NOT_READY'
    if any(x=='ANALYZING' for x in states): return 'ANALYZING'
    available=sum(x=='AVAILABLE' for x in states); failed=sum(x=='FAILED' for x in states); ready=sum(x=='READY' for x in states)
    if available==len(states): return 'AVAILABLE'
    if available>0 and failed>0: return 'PARTIAL'
    if available==0 and failed>0 and ready==0: return 'FAILED'
    return 'READY'

class ChannelIntelligenceService:
    def __init__(self,base_store,metric_store,performance_store,channel_store,campaign_store=None):
        self.base_store=base_store; self.metric_store=metric_store; self.performance_store=performance_store; self.channel_store=channel_store; self.campaign_store=campaign_store or base_store
    def _campaign(self,campaign_id):
        c=self.base_store.get_campaign(campaign_id) if hasattr(self.base_store,'get_campaign') else None
        if c is None: raise ValueError('CAMPAIGN_NOT_FOUND')
        return c
    def _brief(self,campaign_id):
        if hasattr(self.base_store,'_connect'):
            try:
                with self.base_store._connect() as conn:
                    row=conn.execute("SELECT * FROM marketing_campaign_briefs WHERE campaign_id=? ORDER BY version DESC LIMIT 1",(str(campaign_id),)).fetchone()
                if row: return dict(row)
            except Exception: pass
        return {}
    def _latest_channel_kpis(self,campaign_id,channel):
        with self.metric_store._connect() as conn:
            row=conn.execute("SELECT * FROM marketing_channel_kpi_snapshots WHERE campaign_id=? AND UPPER(scope_key)=? ORDER BY calculated_at DESC LIMIT 1",(str(campaign_id),str(channel).upper())).fetchone()
        if not row: return None
        d=dict(row); d['kpis']=json.loads(d.pop('snapshot_json')); return d
    def _channel_metrics(self,campaign_id,channel):
        out={}
        for e in self.metric_store.list_metric_events(campaign_id=campaign_id,channel=channel): out[e['metric_type']]=float(out.get(e['metric_type'],0))+float(e['metric_value'])
        return out
    def _campaign_primary_total(self,campaign_id,name):
        if name in {'reach','impressions','views','engagements','clicks','inquiries','leads','qualified_leads','appointments','conversions','spend','revenue'}:
            return sum(float(e['metric_value']) for e in self.metric_store.list_metric_events(campaign_id=campaign_id) if e['metric_type']==name)
        with self.metric_store._connect() as conn:
            row=conn.execute("SELECT snapshot_json FROM marketing_campaign_kpi_snapshots WHERE campaign_id=? ORDER BY calculated_at DESC LIMIT 1",(str(campaign_id),)).fetchone()
        if not row: return None
        item=json.loads(row['snapshot_json']).get(name,{}); return item.get('value') if item.get('availability')=='AVAILABLE' else None
    def _daily_channel_primary_values(self,campaign_id,channel,primary_name):
        events=self.metric_store.list_metric_events(campaign_id=campaign_id,channel=channel); by_day={}
        for e in events:
            day=str(e['occurred_at'])[:10]; by_day.setdefault(day,{})[e['metric_type']]=by_day.setdefault(day,{}).get(e['metric_type'],0.0)+float(e['metric_value'])
        if primary_name in {'reach','impressions','views','engagements','clicks','inquiries','leads','qualified_leads','appointments','conversions'}:
            return [m.get(primary_name) for _,m in sorted(by_day.items())]
        from marketing_kpi_service import MarketingKPIService
        calc=MarketingKPIService()
        return [(calc.calculate(m).get(primary_name) or {}).get('value') for _,m in sorted(by_day.items())]
    def _quality(self,campaign_id,channel):
        events=self.metric_store.list_metric_events(campaign_id=campaign_id,channel=channel)
        if not events: return {'valid_ratio':None,'sufficient':False}
        valid=sum(1 for e in events if e.get('quality')=='VALID'); return {'valid_ratio':valid/len(events),'sufficient':valid>0}
    @staticmethod
    def _norm_metric_score(value,baseline=None,lower_is_better=False):
        v=_finite(value)
        if v is None: return None
        if baseline is None: return max(0.0,min(100.0,v if v<=100 else 100.0))
        b=_finite(baseline)
        if b is None or b<=0: return None
        ratio=(b/v) if lower_is_better and v>0 else (v/b)
        return max(0.0,min(100.0,70.0*ratio))
    def analyze_channel(self,campaign_id,channel,*,calculated_at=None):
        channel=validate_channel(channel); campaign=self._campaign(campaign_id)
        if self.metric_store.get_state(campaign_id).get('state')!='AVAILABLE' or self.performance_store.get_state(campaign_id).get('state')!='AVAILABLE':
            self.channel_store.set_channel_state(campaign_id,channel,'NOT_READY'); raise ValueError('CHANNEL_INTELLIGENCE_NOT_READY')
        kpi=self._latest_channel_kpis(campaign_id,channel); metrics=self._channel_metrics(campaign_id,channel)
        if not kpi and not metrics: self.channel_store.set_channel_state(campaign_id,channel,'NOT_READY'); raise ValueError('CHANNEL_METRICS_REQUIRED')
        self.channel_store.set_channel_state(campaign_id,channel,'READY'); self.channel_store.set_channel_state(campaign_id,channel,'ANALYZING'); self.channel_store.append_audit(campaign_id,channel,'CHANNEL_ANALYSIS_STARTED',{'analysis_version':CHANNEL_INTELLIGENCE_VERSION})
        try:
            goal=resolve_goal_type(campaign,self._brief(campaign_id)); resolved=resolve_channel_goal_kpis(goal_type=goal,channel_metrics=metrics,channel_kpis=(kpi or {}).get('kpis',{})); primary=resolved['primary']
            campaign_primary=self._campaign_primary_total(campaign_id,primary['name']); contribution=calculate_channel_contribution(primary.get('value'),campaign_primary)
            provisional={'campaign_id':str(campaign_id),'channel':channel,'goal_type':goal,'effectiveness_score':None,'source_type':(kpi or {}).get('source_type','SIMULATED'),'metric_definition_version':(kpi or {}).get('definition_version','v1'),'analysis_version':CHANNEL_INTELLIGENCE_VERSION,'calculated_at':calculated_at or datetime.now(timezone.utc).isoformat()}
            history=self.channel_store.list_snapshots(channel=channel); historical=historical_channel_median(provisional,history)
            primary_score=self._norm_metric_score(primary.get('value'))
            secondary=[]
            for x in resolved['secondary']: secondary.append({'name':x['name'],'score':self._norm_metric_score(x.get('value'),lower_is_better=x['name'] in {'cpl','cpa'})})
            quality=self._quality(campaign_id,channel); eff=calculate_channel_effectiveness(primary_component={'score':primary_score},secondary_components=secondary,contribution=contribution,data_quality=quality)
            daily=self._daily_channel_primary_values(campaign_id,channel,primary['name']); trend=calculate_channel_trend(daily); consistency=calculate_channel_consistency(daily)
            provisional['effectiveness_score']=eff.get('score'); historical=historical_channel_median(provisional,history); previous=compare_previous_same_channel(provisional,history)
            rel=classify_relative_position(eff.get('score'),historical.get('baseline_value'))
            snapshot={**provisional,'primary_kpi':primary['name'],'primary_kpi_value':primary.get('value'),'secondary_kpis':resolved['secondary'],'contribution_share':contribution.get('value'),'contribution_state':contribution.get('state'),'trend':trend,'consistency':consistency,'historical_baseline':historical.get('baseline_value'),'relative_position':rel,'data_quality':quality,'score_breakdown':eff}
            saved=self.channel_store.append_snapshot(snapshot)
            for comp in (previous,historical): self.channel_store.append_comparison({**comp,'campaign_id':str(campaign_id),'channel':channel,'source_type':provisional['source_type'],'metric_definition_version':provisional['metric_definition_version'],'analysis_version':CHANNEL_INTELLIGENCE_VERSION})
            self.channel_store.append_audit(campaign_id,channel,'CHANNEL_BASELINE_CALCULATED',{'status':historical.get('status'),'sample_size':historical.get('sample_size',0)})
            self.channel_store.set_channel_state(campaign_id,channel,'AVAILABLE'); self.channel_store.append_audit(campaign_id,channel,'CHANNEL_ANALYSIS_COMPLETED',{'snapshot_id':saved['snapshot_id']})
            return self.get_campaign_channel(campaign_id,channel)
        except Exception as exc:
            self.channel_store.set_channel_state(campaign_id,channel,'FAILED',last_error=str(exc)); self.channel_store.append_audit(campaign_id,channel,'CHANNEL_ANALYSIS_FAILED',{'error_code':type(exc).__name__}); raise
    def reanalyze_channel(self,campaign_id,channel,*,calculated_at=None): return self.analyze_channel(campaign_id,channel,calculated_at=calculated_at)
    def analyze_campaign_channels(self,campaign_id,*,calculated_at=None):
        self._campaign(campaign_id); results=[]
        for channel in SUPPORTED_CHANNELS:
            try: results.append({'channel':channel,'ok':True,'result':self.analyze_channel(campaign_id,channel,calculated_at=calculated_at)})
            except Exception as exc: results.append({'channel':channel,'ok':False,'error':type(exc).__name__})
        state=derive_channel_aggregate_state(self.channel_store.list_channel_states(campaign_id))
        return {'campaign_id':str(campaign_id),'state':state,'items':results,'performance_mode':'SIMULATED','disclaimer':DISCLAIMER,'external_delivery':'NO_EXTERNAL_DELIVERY'}
    def get_campaign_channels(self,campaign_id):
        items=[]
        for ch in SUPPORTED_CHANNELS:
            snap=self.channel_store.latest_snapshot(campaign_id,ch); items.append({'channel':ch,'state':self.channel_store.get_channel_state(campaign_id,ch).get('state','NOT_READY'),'snapshot':snap})
        return {'campaign_id':str(campaign_id),'state':derive_channel_aggregate_state(self.channel_store.list_channel_states(campaign_id)),'items':items,'performance_mode':'SIMULATED','disclaimer':DISCLAIMER}
    def get_campaign_channel(self,campaign_id,channel):
        channel=validate_channel(channel); return {'campaign_id':str(campaign_id),'channel':channel,'state':self.channel_store.get_channel_state(campaign_id,channel),'snapshot':self.channel_store.latest_snapshot(campaign_id,channel),'performance_mode':'SIMULATED','disclaimer':DISCLAIMER,'baseline_label':'SIMULATED INTERNAL CHANNEL BASELINE'}
    def get_channel_trend(self,campaign_id,channel):
        snap=self.channel_store.latest_snapshot(campaign_id,validate_channel(channel)); return {'campaign_id':str(campaign_id),'channel':str(channel).upper(),'trend':snap.get('trend') if snap else 'INSUFFICIENT_DATA','performance_mode':'SIMULATED','disclaimer':DISCLAIMER}
    def get_channel_comparison(self,campaign_id,channel): return {'campaign_id':str(campaign_id),'channel':validate_channel(channel),'items':self.channel_store.list_comparisons(campaign_id,channel),'baseline_label':'SIMULATED INTERNAL CHANNEL BASELINE','performance_mode':'SIMULATED','disclaimer':DISCLAIMER}
    def get_channel_overview(self,channel):
        channel=validate_channel(channel); snaps=self.channel_store.list_snapshots(channel=channel); latest={}
        for x in snaps: latest[str(x['campaign_id'])]=x
        return {'channel':channel,'analyzed_campaigns':len(latest),'items':list(latest.values()),'performance_mode':'SIMULATED','disclaimer':DISCLAIMER,'baseline_label':'SIMULATED INTERNAL CHANNEL BASELINE'}
