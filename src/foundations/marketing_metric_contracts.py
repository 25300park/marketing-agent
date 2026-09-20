# -*- coding: utf-8 -*-
from __future__ import annotations
from src.foundations.campaign_contracts import PHASE4B_CHANNELS

METRIC_TYPES = (
    'impressions','reach','views','engagements','clicks','inquiries','leads',
    'qualified_leads','appointments','conversions','spend','revenue',
)
LIVE_OUTCOME_METRIC_TYPES = (
    *METRIC_TYPES,
    'watch_time',
)
METRIC_SOURCE_TYPES = ('SIMULATED','REAL','IMPORTED','DERIVED')
ACTIVE_PHASE5_1_SOURCE_TYPES = ('SIMULATED','DERIVED')
LIVE_OUTCOME_METRIC_SOURCE_TYPES = ('REAL','IMPORTED')
METRIC_QUALITY_STATES = ('VALID','PARTIAL','INVALID')
INTELLIGENCE_STATES = ('NOT_READY','READY','SIMULATING','AGGREGATING','AVAILABLE','FAILED')
AGGREGATION_DIMENSIONS = ('DAILY','CAMPAIGN','CHANNEL','CONTENT')
KPI_AVAILABILITY_STATES = ('AVAILABLE','NOT_AVAILABLE','INSUFFICIENT_DATA')


def _validate(value, allowed, code, *, lower=False):
    normalized = str(value or '').strip()
    normalized = normalized.lower() if lower else normalized.upper()
    if normalized not in allowed:
        raise ValueError(code)
    return normalized


def validate_metric_type(value): return _validate(value, METRIC_TYPES, 'METRIC_TYPE_INVALID', lower=True)
def validate_live_metric_type(value): return _validate(value, LIVE_OUTCOME_METRIC_TYPES, 'METRIC_TYPE_INVALID', lower=True)
def validate_metric_source_type(value): return _validate(value, METRIC_SOURCE_TYPES, 'METRIC_SOURCE_TYPE_INVALID')
def validate_metric_quality(value): return _validate(value, METRIC_QUALITY_STATES, 'METRIC_QUALITY_INVALID')
def validate_intelligence_state(value): return _validate(value, INTELLIGENCE_STATES, 'INTELLIGENCE_STATE_INVALID')
def validate_aggregation_dimension(value): return _validate(value, AGGREGATION_DIMENSIONS, 'AGGREGATION_DIMENSION_INVALID')

def _validate_metric_event_for_sources(event, active_source_types, metric_validator=validate_metric_type):
    if not isinstance(event, dict): raise ValueError('METRIC_EVENT_INVALID')
    out=dict(event)
    out['metric_type']=metric_validator(out.get('metric_type'))
    out['source_type']=validate_metric_source_type(out.get('source_type'))
    out['quality']=validate_metric_quality(out.get('quality','VALID'))
    if out['source_type'] not in active_source_types:
        raise ValueError('METRIC_SOURCE_INACTIVE')
    channel=str(out.get('channel') or '').strip().upper()
    if channel not in PHASE4B_CHANNELS: raise ValueError('METRIC_CHANNEL_INVALID')
    out['channel']=channel
    try: value=float(out.get('metric_value'))
    except (TypeError,ValueError): raise ValueError('METRIC_VALUE_INVALID')
    if value < 0: raise ValueError('METRIC_VALUE_INVALID')
    out['metric_value']=value
    confidence=float(out.get('confidence',1.0))
    if confidence < 0 or confidence > 1: raise ValueError('METRIC_CONFIDENCE_INVALID')
    out['confidence']=confidence
    return out


def validate_metric_event(event):
    return _validate_metric_event_for_sources(
        event,
        ACTIVE_PHASE5_1_SOURCE_TYPES,
    )


def validate_live_metric_event(event):
    return _validate_metric_event_for_sources(
        event,
        LIVE_OUTCOME_METRIC_SOURCE_TYPES,
        metric_validator=validate_live_metric_type,
    )
