# -*- coding: utf-8 -*-
from __future__ import annotations

COST_ROI_INTELLIGENCE_VERSION='COST_ROI_INTELLIGENCE/v1'
SCOPE_TYPES=('CAMPAIGN','CHANNEL','CONTENT')
SCOPE_STATES=('NOT_READY','READY','ANALYZING','AVAILABLE','FAILED')
AGGREGATE_STATES=('NOT_READY','READY','ANALYZING','AVAILABLE','PARTIAL','FAILED')
CLASSIFICATIONS=('EXCELLENT','EFFICIENT','WATCH','INEFFICIENT','INSUFFICIENT_DATA')
RELATIVE_POSITIONS=('BETTER_THAN_BASELINE','NEAR_BASELINE','WORSE_THAN_BASELINE','INSUFFICIENT_BASELINE')
BREAK_EVEN_STATES=('ABOVE_MARKETING_SPEND_BREAK_EVEN','AT_MARKETING_SPEND_BREAK_EVEN','BELOW_MARKETING_SPEND_BREAK_EVEN','NOT_AVAILABLE')
LOWER_IS_BETTER=frozenset({'cpm','cost_per_engagement','cpc','cpl','cpql','cost_per_appointment','cpa'})
HIGHER_IS_BETTER=frozenset({'roas','marketing_roi','revenue_less_marketing_spend'})
ALL_ECONOMIC_METRICS=LOWER_IS_BETTER|HIGHER_IS_BETTER
SCORE_WEIGHTS={'cost_efficiency':0.35,'return_efficiency':0.35,'goal_alignment':0.15,'historical_position':0.10,'data_quality':0.05}
RELATIVE_TOLERANCE=0.10
GOAL_COST_KPIS={
    'AWARENESS':{'primary':('cpm',),'secondary':()},
    'ENGAGEMENT':{'primary':('cost_per_engagement',),'secondary':()},
    'TRAFFIC':{'primary':('cpc',),'secondary':()},
    'LEAD_GENERATION':{'primary':('cpl','cpql'),'secondary':('cost_per_appointment',)},
    'CONVERSION':{'primary':('cpa','roas'),'secondary':('marketing_roi',)},
}

def _validate(value,allowed,code):
    v=str(value or '').upper()
    if v not in allowed: raise ValueError(code)
    return v

def validate_scope_type(v): return _validate(v,SCOPE_TYPES,'COST_ROI_SCOPE_TYPE_INVALID')
def validate_scope_state(v): return _validate(v,SCOPE_STATES,'COST_ROI_SCOPE_STATE_INVALID')
def validate_classification(v): return _validate(v,CLASSIFICATIONS,'COST_ROI_CLASSIFICATION_INVALID')
def validate_relative_position(v): return _validate(v,RELATIVE_POSITIONS,'COST_ROI_RELATIVE_POSITION_INVALID')
def metric_direction(name):
    n=str(name or '').lower()
    if n in LOWER_IS_BETTER:return 'LOWER_IS_BETTER'
    if n in HIGHER_IS_BETTER:return 'HIGHER_IS_BETTER'
    raise ValueError('COST_ROI_METRIC_DIRECTION_UNKNOWN')
