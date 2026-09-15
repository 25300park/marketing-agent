# -*- coding: utf-8 -*-
from __future__ import annotations
from statistics import median
from src.foundations.content_intelligence_contracts import CONTENT_INTELLIGENCE_VERSION,RELATIVE_POSITION_TOLERANCE

def is_content_comparison_compatible(current,candidate):
    if str(current.get('channel','')).upper()!=str(candidate.get('channel','')).upper(): return False
    if current.get('goal_type')!=candidate.get('goal_type'): return False
    ct=str(current.get('content_type','UNKNOWN')).upper(); cand=str(candidate.get('content_type','UNKNOWN')).upper()
    if ct!='UNKNOWN' and cand!='UNKNOWN' and ct!=cand: return False
    for k in ('source_type','metric_definition_version','analysis_version'):
        if current.get(k)!=candidate.get(k): return False
    return current.get('analysis_version')==CONTENT_INTELLIGENCE_VERSION

def historical_content_median(current,history,*,min_contents=3):
    current_sid=current.get('snapshot_id')
    candidates=[x for x in history if (not current_sid or x.get('snapshot_id')!=current_sid) and is_content_comparison_compatible(current,x) and x.get('effectiveness_score') is not None and not (x.get('campaign_id')==current.get('campaign_id') and x.get('content_ref')==current.get('content_ref') and x.get('content_version')==current.get('content_version'))]
    if len(candidates)<min_contents: return {'comparison_type':'HISTORICAL_CONTENT_MEDIAN','status':'INSUFFICIENT_BASELINE','baseline_value':None,'current_value':current.get('effectiveness_score'),'sample_size':len(candidates)}
    b=float(median(float(x['effectiveness_score']) for x in candidates)); cur=current.get('effectiveness_score'); delta=(float(cur)-b) if cur is not None else None
    return {'comparison_type':'HISTORICAL_CONTENT_MEDIAN','status':'AVAILABLE','baseline_value':b,'current_value':cur,'comparison_delta':delta,'comparison_delta_pct':(delta/b if delta is not None and b else None),'sample_size':len(candidates)}

def classify_content_relative_position(current_value,baseline_value,*,analysis_version=CONTENT_INTELLIGENCE_VERSION):
    if analysis_version!=CONTENT_INTELLIGENCE_VERSION: raise ValueError('CONTENT_INTELLIGENCE_VERSION_UNSUPPORTED')
    if current_value is None or baseline_value is None or float(baseline_value)==0: return 'INSUFFICIENT_BASELINE'
    ratio=(float(current_value)-float(baseline_value))/abs(float(baseline_value))
    if ratio>RELATIVE_POSITION_TOLERANCE: return 'ABOVE_BASELINE'
    if ratio<-RELATIVE_POSITION_TOLERANCE: return 'BELOW_BASELINE'
    return 'NEAR_BASELINE'
