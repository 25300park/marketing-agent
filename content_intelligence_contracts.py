# -*- coding: utf-8 -*-
from __future__ import annotations
import hashlib

CONTENT_INTELLIGENCE_VERSION='CONTENT_INTELLIGENCE/v1'
PERFORMANCE_CLASSIFICATIONS=('EXCEPTIONAL','STRONG','AVERAGE','WEAK','INSUFFICIENT_DATA')
LONGEVITY_STATES=('SUSTAINED','PEAKED_EARLY','LATE_GROWTH','SHORT_LIVED','INSUFFICIENT_DATA')
CONSISTENCY_STATES=('CONSISTENT','VARIABLE','VOLATILE','INSUFFICIENT_DATA')
CONTENT_STATES=('NOT_READY','READY','ANALYZING','AVAILABLE','FAILED')
CONTENT_AGGREGATE_STATES=('NOT_READY','READY','ANALYZING','AVAILABLE','PARTIAL','FAILED')
BASELINE_STATUSES=('AVAILABLE','INSUFFICIENT_BASELINE','INCOMPATIBLE')
RELATIVE_POSITIONS=('ABOVE_BASELINE','NEAR_BASELINE','BELOW_BASELINE','INSUFFICIENT_BASELINE')
CLASSIFICATION_THRESHOLDS={'EXCEPTIONAL':85.0,'STRONG':70.0,'AVERAGE':45.0}
CONSISTENCY_CV_THRESHOLDS={'CONSISTENT_MAX':0.15,'VARIABLE_MAX':0.50}
RELATIVE_POSITION_TOLERANCE=0.10
EFFECTIVENESS_WEIGHTS={'primary':0.40,'secondary':0.20,'channel_contribution':0.15,'campaign_contribution':0.10,'engagement_quality':0.10,'quality':0.05}
SUPPORTED_CONTENT_TYPES=('POST','IMAGE','CAROUSEL','SHORT_VIDEO','LONG_VIDEO','ARTICLE','MESSAGE','MASTER_ADAPTATION','UNKNOWN')

def validate_content_state(value):
    v=str(value).upper()
    if v not in CONTENT_STATES: raise ValueError('CONTENT_INTELLIGENCE_STATE_INVALID')
    return v

def canonicalize_content_identity(*,campaign_id,channel,content_ref,content_type='UNKNOWN',content_version='v1'):
    ref=str(content_ref or '').strip()
    if not ref: raise ValueError('CONTENT_REF_REQUIRED')
    ch=str(channel or '').strip().upper()
    if not ch: raise ValueError('CHANNEL_REQUIRED')
    ctype=str(content_type or 'UNKNOWN').strip().upper()
    version=str(content_version or '').strip()
    if not version: raise ValueError('CONTENT_VERSION_REQUIRED')
    raw=f'{campaign_id}|{ch}|{ref}|{ctype}|{version}'
    return {'campaign_id':str(campaign_id),'channel':ch,'content_ref':ref,'content_type':ctype,'content_version':version,'analysis_identity':hashlib.sha256(raw.encode()).hexdigest()[:32]}
