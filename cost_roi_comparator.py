# -*- coding: utf-8 -*-
from __future__ import annotations
from statistics import median
from src.foundations.cost_roi_contracts import COST_ROI_INTELLIGENCE_VERSION,RELATIVE_TOLERANCE,metric_direction

BASELINE_METRICS=('cpm','cost_per_engagement','cpc','cpl','cpql','cost_per_appointment','cpa','roas','marketing_roi','revenue_less_marketing_spend')

def is_cost_roi_comparison_compatible(current,candidate):
    if not current or not candidate:return False
    for key in ('goal_type','scope_type','source_type','currency_code','metric_definition_version','analysis_version'):
        if str(current.get(key,''))!=str(candidate.get(key,'')):return False
    if str(current.get('analysis_version'))!=COST_ROI_INTELLIGENCE_VERSION:return False
    scope=str(current.get('scope_type','')).upper()
    if scope=='CHANNEL' and str(current.get('channel','')).upper()!=str(candidate.get('channel','')).upper():return False
    if scope=='CONTENT':
        if str(current.get('channel','')).upper()!=str(candidate.get('channel','')).upper():return False
        if str(current.get('content_type',''))!=str(candidate.get('content_type','')):return False
    if str(current.get('campaign_id'))==str(candidate.get('campaign_id')):return False
    return True

def historical_cost_roi_median(current,history,*,min_samples=3):
    compatible=[x for x in (history or []) if is_cost_roi_comparison_compatible(current,x)]
    if len(compatible)<min_samples:return {'status':'INSUFFICIENT_BASELINE','sample_size':len(compatible),'metrics':{}}
    metrics={}
    for name in BASELINE_METRICS:
        vals=[float(x[name]) for x in compatible if x.get(name) is not None]
        if len(vals)>=min_samples:metrics[name]=median(vals)
    return {'status':'AVAILABLE' if metrics else 'INSUFFICIENT_BASELINE','sample_size':len(compatible),'metrics':metrics}

def classify_cost_roi_relative_position(*,metric_name,current_value,baseline_value,analysis_version=COST_ROI_INTELLIGENCE_VERSION):
    if analysis_version!=COST_ROI_INTELLIGENCE_VERSION:raise ValueError('COST_ROI_INTELLIGENCE_VERSION_UNSUPPORTED')
    if current_value is None or baseline_value is None:return 'INSUFFICIENT_BASELINE'
    cur=float(current_value); base=float(baseline_value)
    if base==0:
        return 'NEAR_BASELINE' if cur==0 else 'INSUFFICIENT_BASELINE'
    ratio=cur/base; direction=metric_direction(metric_name)
    if abs(ratio-1.0)<=RELATIVE_TOLERANCE:return 'NEAR_BASELINE'
    if direction=='LOWER_IS_BETTER':return 'BETTER_THAN_BASELINE' if ratio<1 else 'WORSE_THAN_BASELINE'
    return 'BETTER_THAN_BASELINE' if ratio>1 else 'WORSE_THAN_BASELINE'

def build_relative_positions(current,baseline):
    metrics=(baseline or {}).get('metrics') or {}; out={}
    for name in BASELINE_METRICS:
        out[name]=classify_cost_roi_relative_position(metric_name=name,current_value=current.get(name),baseline_value=metrics.get(name))
    return out
