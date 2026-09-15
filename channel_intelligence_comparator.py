# -*- coding: utf-8 -*-
from __future__ import annotations
from statistics import median
from src.foundations.channel_intelligence_contracts import CHANNEL_INTELLIGENCE_VERSION, RELATIVE_POSITION_TOLERANCE

def is_channel_comparison_compatible(current,candidate):
    if not current or not candidate: return False
    if str(current.get('channel','')).upper()!=str(candidate.get('channel','')).upper(): return False
    if current.get('goal_type')!=candidate.get('goal_type'): return False
    if current.get('source_type')!=candidate.get('source_type'): return False
    if current.get('metric_definition_version')!=candidate.get('metric_definition_version'): return False
    if current.get('analysis_version',CHANNEL_INTELLIGENCE_VERSION)!=candidate.get('analysis_version',CHANNEL_INTELLIGENCE_VERSION): return False
    return str(current.get('source_type','')).upper()=='SIMULATED'

def _delta(current,baseline):
    if current is None or baseline is None: return (None,None)
    current=float(current); baseline=float(baseline); d=current-baseline
    pct=(d/abs(baseline)) if baseline!=0 else None
    return d,pct

def compare_previous_same_channel(current,history):
    items=[x for x in history if str(x.get('campaign_id'))!=str(current.get('campaign_id')) and is_channel_comparison_compatible(current,x)]
    if not items:
        return {'comparison_type':'PREVIOUS_SAME_CHANNEL','status':'INSUFFICIENT_BASELINE','baseline_value':None,'current_value':current.get('effectiveness_score'),'baseline_campaign_id':''}
    items.sort(key=lambda x:(str(x.get('calculated_at','')),str(x.get('snapshot_id',''))))
    prior=items[-1]; baseline=prior.get('effectiveness_score'); cur=current.get('effectiveness_score'); d,p=_delta(cur,baseline)
    return {'comparison_type':'PREVIOUS_SAME_CHANNEL','status':'AVAILABLE','baseline_value':baseline,'current_value':cur,'comparison_delta':d,'comparison_delta_pct':p,'baseline_campaign_id':str(prior.get('campaign_id',''))}

def historical_channel_median(current,history,*,min_campaigns=3):
    items=[x for x in history if str(x.get('campaign_id'))!=str(current.get('campaign_id')) and is_channel_comparison_compatible(current,x) and x.get('effectiveness_score') is not None]
    if len(items)<int(min_campaigns):
        return {'comparison_type':'HISTORICAL_SAME_CHANNEL','status':'INSUFFICIENT_BASELINE','baseline_value':None,'current_value':current.get('effectiveness_score'),'sample_size':len(items)}
    vals=[float(x['effectiveness_score']) for x in items]; baseline=float(median(vals)); cur=current.get('effectiveness_score'); d,p=_delta(cur,baseline)
    return {'comparison_type':'HISTORICAL_SAME_CHANNEL','status':'AVAILABLE','baseline_value':baseline,'current_value':cur,'comparison_delta':d,'comparison_delta_pct':p,'sample_size':len(items)}

def classify_relative_position(current_value,baseline_value,*,analysis_version=CHANNEL_INTELLIGENCE_VERSION):
    if analysis_version!=CHANNEL_INTELLIGENCE_VERSION: raise ValueError('CHANNEL_INTELLIGENCE_VERSION_UNSUPPORTED')
    if current_value is None or baseline_value is None: return 'INSUFFICIENT_BASELINE'
    b=float(baseline_value); c=float(current_value)
    if b==0: return 'NEAR_BASELINE' if c==0 else 'ABOVE_BASELINE'
    delta=(c-b)/abs(b)
    if delta>RELATIVE_POSITION_TOLERANCE: return 'ABOVE_BASELINE'
    if delta<-RELATIVE_POSITION_TOLERANCE: return 'BELOW_BASELINE'
    return 'NEAR_BASELINE'
