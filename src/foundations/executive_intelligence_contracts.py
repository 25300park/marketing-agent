# -*- coding: utf-8 -*-
from __future__ import annotations


VERSION = 'EXECUTIVE_INTELLIGENCE_DATA_FOUNDATION/v1'


HEALTH_STATES = (
    'HEALTHY',
    'WATCH',
    'WARNING',
    'CRITICAL',
    'UNKNOWN',
)


FRESHNESS_STATES = (
    'FRESH',
    'STALE',
    'EXPIRED',
    'UNKNOWN',
)


READINESS_STATES = (
    'READY',
    'DEGRADED',
    'BLOCKED',
    'STALE',
    'UNKNOWN',
    'INCOMPLETE',
)


EXECUTIVE_METRIC_DEFINITION_FIELDS = (
    'metric_id',
    'metric_name',
    'metric_type',
    'unit',
    'description',
    'source_type',
)


EXECUTIVE_METRIC_OBSERVATION_FIELDS = (
    'observation_id',
    'metric_id',
    'metric_value',
    'observed_at',
    'source_type',
    'quality',
    'confidence',
)


EXECUTIVE_KPI_SNAPSHOT_FIELDS = (
    'snapshot_id',
    'metric_id',
    'metric_value',
    'health_state',
    'freshness',
    'observed_at',
)


EXECUTIVE_EVIDENCE_LINK_FIELDS = (
    'evidence_id',
    'source_type',
    'source_ref',
    'linked_at',
)


EXECUTIVE_READINESS_FIELDS = (
    'readiness',
    'reason',
    'evaluated_at',
)


def _validate(value, allowed, code):
    normalized = str(value or '').strip().upper()
    if normalized not in allowed:
        raise ValueError(code)
    return normalized


def validate_health_state(value):
    return _validate(
        value,
        HEALTH_STATES,
        'INVALID_HEALTH_STATE',
    )


def validate_freshness_state(value):
    return _validate(
        value,
        FRESHNESS_STATES,
        'INVALID_FRESHNESS_STATE',
    )


def validate_readiness_state(value):
    return _validate(
        value,
        READINESS_STATES,
        'INVALID_READINESS_STATE',
    )


METRIC_SOURCE_TYPES = (
    'SIMULATED',
    'REAL',
    'IMPORTED',
    'DERIVED',
)

METRIC_QUALITY_STATES = (
    'VALID',
    'PARTIAL',
    'INVALID',
)

METRIC_TYPES = (
    'impressions',
    'reach',
    'views',
    'engagements',
    'clicks',
    'inquiries',
    'leads',
    'qualified_leads',
    'appointments',
    'conversions',
    'spend',
    'revenue',
)


def validate_metric_type(value):
    normalized = str(value or '').strip().lower()
    if normalized not in METRIC_TYPES:
        raise ValueError('METRIC_TYPE_INVALID')
    return normalized.upper()


def validate_metric_source_type(value):
    return _validate(
        value,
        METRIC_SOURCE_TYPES,
        'METRIC_SOURCE_TYPE_INVALID',
    )


def validate_metric_quality(value):
    return _validate(
        value,
        METRIC_QUALITY_STATES,
        'METRIC_QUALITY_INVALID',
    )


def _require_dict(value, code):
    if not isinstance(value, dict):
        raise ValueError(code)
    return dict(value)


def _require_field(data, field, code):
    if field not in data or str(data.get(field) or '').strip() == '':
        raise ValueError(code)


def _validate_non_negative_number(value, code):
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValueError(code)
    if number < 0:
        raise ValueError(code)
    return number


def _validate_confidence(value):
    try:
        confidence = float(value)
    except (TypeError, ValueError):
        raise ValueError('METRIC_CONFIDENCE_INVALID')
    if confidence < 0 or confidence > 1:
        raise ValueError('METRIC_CONFIDENCE_INVALID')
    return confidence


def validate_metric_definition(value):
    data = _require_dict(
        value,
        'METRIC_DEFINITION_INVALID',
    )

    for field in (
        'metric_id',
        'metric_name',
        'metric_type',
        'unit',
        'source_type',
    ):
        _require_field(
            data,
            field,
            'METRIC_DEFINITION_FIELD_REQUIRED',
        )

    data['metric_id'] = str(data['metric_id']).strip()
    data['metric_name'] = str(data['metric_name']).strip()
    data['metric_type'] = validate_metric_type(data['metric_type'])
    data['unit'] = str(data['unit']).strip()
    data['description'] = str(data.get('description') or '').strip()
    data['source_type'] = validate_metric_source_type(
        data['source_type']
    )

    return data


def validate_metric_observation(value):
    data = _require_dict(
        value,
        'METRIC_OBSERVATION_INVALID',
    )

    for field in (
        'observation_id',
        'metric_id',
        'observed_at',
        'source_type',
        'quality',
    ):
        _require_field(
            data,
            field,
            'METRIC_OBSERVATION_FIELD_REQUIRED',
        )

    data['observation_id'] = str(data['observation_id']).strip()
    data['metric_id'] = str(data['metric_id']).strip()
    data['metric_value'] = _validate_non_negative_number(
        data.get('metric_value'),
        'METRIC_VALUE_INVALID',
    )
    data['observed_at'] = str(data['observed_at']).strip()
    data['source_type'] = validate_metric_source_type(
        data['source_type']
    )
    data['quality'] = validate_metric_quality(
        data['quality']
    )
    data['confidence'] = _validate_confidence(
        data.get('confidence', 1.0)
    )

    return data


def validate_kpi_snapshot(value):
    data = _require_dict(
        value,
        'KPI_SNAPSHOT_INVALID',
    )

    for field in (
        'snapshot_id',
        'metric_id',
        'observed_at',
    ):
        _require_field(
            data,
            field,
            'KPI_SNAPSHOT_FIELD_REQUIRED',
        )

    data['snapshot_id'] = str(data['snapshot_id']).strip()
    data['metric_id'] = str(data['metric_id']).strip()
    data['metric_value'] = _validate_non_negative_number(
        data.get('metric_value'),
        'METRIC_VALUE_INVALID',
    )
    data['health_state'] = validate_health_state(
        data.get('health_state')
    )
    data['freshness'] = validate_freshness_state(
        data.get('freshness')
    )
    data['observed_at'] = str(data['observed_at']).strip()

    return data


_EVIDENCE_SECRET_TOKENS = (
    'api_key',
    'access_token',
    'refresh_token',
    'password',
    'secret',
    'credential',
    'raw_pii',
)


def validate_evidence_link(value):
    data = _require_dict(
        value,
        'EVIDENCE_LINK_INVALID',
    )

    for field in (
        'evidence_id',
        'source_type',
        'source_ref',
        'linked_at',
    ):
        _require_field(
            data,
            field,
            'EVIDENCE_LINK_FIELD_REQUIRED',
        )

    source_ref = str(data['source_ref']).strip()
    lowered = source_ref.lower()

    if any(token in lowered for token in _EVIDENCE_SECRET_TOKENS):
        raise ValueError(
            'EVIDENCE_SOURCE_REF_SECRET_FORBIDDEN'
        )

    data['evidence_id'] = str(data['evidence_id']).strip()
    data['source_type'] = str(data['source_type']).strip().upper()
    data['source_ref'] = source_ref
    data['linked_at'] = str(data['linked_at']).strip()

    return data


def validate_readiness(value):
    data = _require_dict(
        value,
        'READINESS_INVALID',
    )

    _require_field(
        data,
        'readiness',
        'READINESS_REQUIRED',
    )

    if not str(data.get('evaluated_at') or '').strip():
        raise ValueError('READINESS_EVALUATED_AT_REQUIRED')

    if not str(data.get('reason') or '').strip():
        raise ValueError('READINESS_REASON_REQUIRED')

    data['readiness'] = validate_readiness_state(
        data['readiness']
    )
    data['reason'] = str(data['reason']).strip()
    data['evaluated_at'] = str(data['evaluated_at']).strip()

    return data
