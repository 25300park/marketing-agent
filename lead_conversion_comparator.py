# -*- coding: utf-8 -*-
from __future__ import annotations
from statistics import median
from src.foundations.lead_conversion_contracts import *

def is_funnel_comparison_compatible(current,candidate):
    a=current or {}; b=candidate or {}
    for k in ('goal_type','scope_type','source_type','metric_definition_version','analysis_version'):
        if str(a.get(k,''))!=str(b.get(k,'')): return False
    st=str(a.get('scope_type','')).upper()
    if st in {'CHANNEL','CONTENT'} and str(a.get('channel','')).upper()!=str(b.get('channel','')).upper(): return False
    if st=='CONTENT' and str(a.get('content_type','UNKNOWN')).upper()!=str(b.get('content_type','UNKNOWN')).upper(): return False
    return str(a.get('source_type','')).upper()=='SIMULATED'

def historical_funnel_median(current,history,*,min_samples=3):
    vals=[]; stage_values={}
    for h in history or []:
        if not is_funnel_comparison_compatible(current,h): continue
        if current.get('snapshot_id') and h.get('snapshot_id')==current.get('snapshot_id'): continue
        v=h.get('funnel_health_score')
        if v is not None:
            vals.append(float(v))
        rates=h.get('stage_rates') or {}
        for name,item in rates.items():
            rv=item.get('value') if isinstance(item,dict) else item
            if rv is not None: stage_values.setdefault(name,[]).append(float(rv))
    if len(vals)<min_samples:
        return {'comparison_type':'HISTORICAL_MEDIAN','status':'INSUFFICIENT_BASELINE','baseline_value':None,'sample_size':len(vals),'stage_baselines':{}}
    return {'comparison_type':'HISTORICAL_MEDIAN','status':'AVAILABLE','baseline_value':median(vals),'sample_size':len(vals),'stage_baselines':{k:median(v) for k,v in stage_values.items() if len(v)>=min_samples}}

def classify_funnel_relative_position(current_value,baseline_value,*,analysis_version=LEAD_CONVERSION_INTELLIGENCE_VERSION):
    if analysis_version!=LEAD_CONVERSION_INTELLIGENCE_VERSION: raise ValueError('LEAD_CONVERSION_INTELLIGENCE_VERSION_UNSUPPORTED')
    if current_value is None or baseline_value is None or float(baseline_value)<=0:return 'INSUFFICIENT_BASELINE'
    ratio=float(current_value)/float(baseline_value)
    if ratio>1+RELATIVE_POSITION_TOLERANCE:return 'ABOVE_BASELINE'
    if ratio<1-RELATIVE_POSITION_TOLERANCE:return 'BELOW_BASELINE'
    return 'NEAR_BASELINE'

def detect_funnel_bottleneck(stage_rates,historical_baseline):
    baselines=(historical_baseline or {}).get('stage_baselines') or {}
    evidence=[]
    for stage,item in (stage_rates or {}).items():
        cur=item.get('value') if isinstance(item,dict) else item; base=baselines.get(stage)
        if cur is None or base is None or float(base)<=0: continue
        ratio=float(cur)/float(base)
        state='HEALTHY' if ratio>=BOTTLENECK_THRESHOLDS['HEALTHY_MIN'] else ('WATCH' if ratio>=BOTTLENECK_THRESHOLDS['WATCH_MIN'] else 'BOTTLENECK')
        evidence.append({'stage':stage,'current_rate':float(cur),'baseline_rate':float(base),'baseline_ratio':ratio,'state':state})
    if not evidence:
        status='INSUFFICIENT_BASELINE' if (historical_baseline or {}).get('status')!='AVAILABLE' else 'INSUFFICIENT_DATA'
        return {'stage':None,'state':status,'evidence':[]}
    evidence.sort(key=lambda x:x['baseline_ratio'])
    worst=evidence[0]
    return {'stage':worst['stage'],'state':worst['state'],'evidence':evidence}
