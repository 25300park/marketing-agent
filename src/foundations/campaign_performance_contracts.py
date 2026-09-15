# -*- coding: utf-8 -*-
from __future__ import annotations

CAMPAIGN_GOAL_TYPES=('AWARENESS','ENGAGEMENT','TRAFFIC','LEAD_GENERATION','CONVERSION')
PERFORMANCE_CLASSIFICATIONS=('EXCEEDING','ON_TRACK','WATCH','UNDERPERFORMING','INSUFFICIENT_DATA')
PERFORMANCE_TRENDS=('IMPROVING','STABLE','DECLINING','INSUFFICIENT_DATA')
PERFORMANCE_STATES=('NOT_READY','READY','ANALYZING','AVAILABLE','FAILED')
COMPARISON_TYPES=('PREVIOUS_CAMPAIGN','SAME_TEMPLATE','SAME_GOAL')
BASELINE_STATUSES=('AVAILABLE','INSUFFICIENT_BASELINE','INCOMPATIBLE')
ANALYSIS_VERSION='CAMPAIGN_PERFORMANCE/v1'

GOAL_KPI_MAPPING={
    'AWARENESS':{'primary':'reach','secondary':('impressions','views')},
    'ENGAGEMENT':{'primary':'engagement_rate','secondary':('engagements',)},
    'TRAFFIC':{'primary':'ctr','secondary':('clicks',)},
    'LEAD_GENERATION':{'primary':'leads','secondary':('inquiry_rate','cpl')},
    'CONVERSION':{'primary':'conversions','secondary':('conversion_rate','cpa')},
}

TEMPLATE_GOAL_GUIDANCE={
    'BRAND AWARENESS':('AWARENESS',),
    'NEW LISTING LAUNCH':('AWARENESS','TRAFFIC'),
    'BGC RENTAL':('LEAD_GENERATION',),
    'SALE PROMOTION':('LEAD_GENERATION','CONVERSION'),
    'LEAD GENERATION':('LEAD_GENERATION',),
    'PROJECT PROMOTION':('TRAFFIC','LEAD_GENERATION'),
}

def _validate(value, allowed, code):
    v=str(value or '').strip().upper()
    if v not in allowed: raise ValueError(code)
    return v

def validate_goal_type(value): return _validate(value,CAMPAIGN_GOAL_TYPES,'CAMPAIGN_GOAL_TYPE_INVALID')
def validate_performance_classification(value): return _validate(value,PERFORMANCE_CLASSIFICATIONS,'PERFORMANCE_CLASSIFICATION_INVALID')
def validate_performance_trend(value): return _validate(value,PERFORMANCE_TRENDS,'PERFORMANCE_TREND_INVALID')
def validate_performance_state(value): return _validate(value,PERFORMANCE_STATES,'PERFORMANCE_STATE_INVALID')
def validate_comparison_type(value): return _validate(value,COMPARISON_TYPES,'CAMPAIGN_COMPARISON_TYPE_INVALID')
