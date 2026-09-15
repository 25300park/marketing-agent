# -*- coding: utf-8 -*-
from __future__ import annotations
from statistics import median
from src.foundations.campaign_performance_contracts import ANALYSIS_VERSION,validate_comparison_type

def is_comparison_compatible(current,candidate,*,require_same_goal=True):
    if not current or not candidate: return False
    if str(current.get('source_type')) != str(candidate.get('source_type')): return False
    if str(current.get('metric_definition_version')) != str(candidate.get('metric_definition_version')): return False
    if str(current.get('analysis_version')) != str(candidate.get('analysis_version')): return False
    if require_same_goal and str(current.get('goal_type')) != str(candidate.get('goal_type')): return False
    return True

def _delta(current,baseline):
    if current is None or baseline is None: return (None,None)
    d=float(current)-float(baseline)
    pct=None if float(baseline)==0 else d/abs(float(baseline))
    return (d,pct)

def compare_previous_campaign(current,history):
    candidates=[x for x in history if str(x.get('campaign_id'))!=str(current.get('campaign_id')) and is_comparison_compatible(current,x)]
    candidates.sort(key=lambda x:(str(x.get('calculated_at','')),str(x.get('snapshot_id',''))))
    if not candidates:
        return {'comparison_type':'PREVIOUS_CAMPAIGN','status':'INSUFFICIENT_BASELINE','baseline_campaign_id':None,'baseline_value':None,'current_value':current.get('primary_kpi_value'),'comparison_delta':None,'comparison_delta_pct':None}
    prior=candidates[-1]; baseline=prior.get('primary_kpi_value'); now=current.get('primary_kpi_value'); d,p=_delta(now,baseline)
    return {'comparison_type':'PREVIOUS_CAMPAIGN','status':'AVAILABLE','baseline_campaign_id':prior.get('campaign_id'),'baseline_value':baseline,'current_value':now,'comparison_delta':d,'comparison_delta_pct':p}

def historical_median_baseline(current,history,*,comparison_type,min_campaigns=3):
    comparison_type=validate_comparison_type(comparison_type)
    if comparison_type not in {'SAME_TEMPLATE','SAME_GOAL'}: raise ValueError('HISTORICAL_BASELINE_TYPE_INVALID')
    candidates=[]
    for x in history:
        if str(x.get('campaign_id'))==str(current.get('campaign_id')): continue
        if not is_comparison_compatible(current,x,require_same_goal=(comparison_type=='SAME_GOAL')): continue
        if comparison_type=='SAME_TEMPLATE' and str(x.get('template_version_id') or '')!=str(current.get('template_version_id') or ''): continue
        if x.get('primary_kpi')!=current.get('primary_kpi'): continue
        if x.get('primary_kpi_value') is None: continue
        candidates.append(x)
    if len(candidates)<int(min_campaigns):
        return {'comparison_type':comparison_type,'status':'INSUFFICIENT_BASELINE','sample_size':len(candidates),'baseline_value':None,'current_value':current.get('primary_kpi_value'),'comparison_delta':None,'comparison_delta_pct':None}
    baseline=float(median([float(x['primary_kpi_value']) for x in candidates])); now=current.get('primary_kpi_value'); d,p=_delta(now,baseline)
    return {'comparison_type':comparison_type,'status':'AVAILABLE','sample_size':len(candidates),'baseline_value':baseline,'current_value':now,'comparison_delta':d,'comparison_delta_pct':p,'baseline_label':'SIMULATED INTERNAL BASELINE'}
