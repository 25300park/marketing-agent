# -*- coding: utf-8 -*-
from __future__ import annotations


VERSION = "EXECUTIVE_KPI_AGGREGATION_CONTRACTS/v1"


KPI_DIMENSIONS = (
    "GLOBAL",
    "CAMPAIGN",
    "CHANNEL",
    "CONTENT",
    "PROVIDER",
)


PERIOD_TYPES = (
    "DAILY",
    "WEEKLY",
    "MONTHLY",
    "CUSTOM",
)


AGGREGATION_TYPES = (
    "SUM",
    "COUNT",
    "AVERAGE",
    "LATEST",
    "RATIO",
    "DERIVED",
)


KPI_AVAILABILITY_STATES = (
    "AVAILABLE",
    "NOT_AVAILABLE",
    "UNKNOWN",
    "INSUFFICIENT_DATA",
)


EXECUTIVE_KPI_DEFINITION_FIELDS = (
    "kpi_id",
    "kpi_name",
    "unit",
    "aggregation_type",
    "dimension",
    "description",
)


EXECUTIVE_KPI_SOURCE_BINDING_FIELDS = (
    "kpi_id",
    "source_phase",
    "source_domain",
    "source_metric",
    "required",
)


EXECUTIVE_AGGREGATION_WINDOW_FIELDS = (
    "period_type",
    "period_start",
    "period_end",
)


EXECUTIVE_AGGREGATION_REQUEST_FIELDS = (
    "request_id",
    "kpi_id",
    "dimension",
    "window",
)


EXECUTIVE_AGGREGATION_RESULT_FIELDS = (
    "result_id",
    "kpi_id",
    "value",
    "unit",
    "dimension",
    "period_start",
    "period_end",
    "availability",
    "source_refs",
    "evidence_fingerprint",
)
