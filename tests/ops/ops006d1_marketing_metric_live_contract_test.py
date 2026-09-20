from datetime import datetime, timezone

from src.foundations.marketing_metric_contracts import (
    ACTIVE_PHASE5_1_SOURCE_TYPES,
    LIVE_OUTCOME_METRIC_SOURCE_TYPES,
    LIVE_OUTCOME_METRIC_TYPES,
    METRIC_TYPES,
    validate_live_metric_event,
    validate_metric_event,
)


assert (
    "watch_time"
    not in METRIC_TYPES
)

assert (
    "watch_time"
    in LIVE_OUTCOME_METRIC_TYPES
)

assert set(METRIC_TYPES) == {
    "impressions",
    "reach",
    "views",
    "engagements",
    "clicks",
    "inquiries",
    "leads",
    "qualified_leads",
    "appointments",
    "conversions",
    "spend",
    "revenue",
}

assert (
    ACTIVE_PHASE5_1_SOURCE_TYPES
    == (
        "SIMULATED",
        "DERIVED",
    )
)

assert (
    LIVE_OUTCOME_METRIC_SOURCE_TYPES
    == (
        "REAL",
        "IMPORTED",
    )
)

base = {
    "campaign_id":
        "OPS006D1",
    "channel":
        "FACEBOOK",
    "content_ref":
        "CONTENT-1",
    "metric_type":
        "watch_time",
    "metric_value":
        120,
    "occurred_at":
        datetime.now(
            timezone.utc
        ).isoformat(),
    "source_type":
        "REAL",
    "source_ref":
        "live_outcome:test",
    "simulation_run_id":
        "",
    "confidence":
        1.0,
    "quality":
        "VALID",
}

validated = (
    validate_live_metric_event(
        dict(
            base
        )
    )
)

assert (
    validated[
        "metric_type"
    ]
    == "watch_time"
)

assert (
    validated[
        "source_type"
    ]
    == "REAL"
)

standard_path_event = dict(
    base,
    metric_type="clicks",
)

try:
    validate_metric_event(
        standard_path_event
    )
except ValueError as exc:
    assert str(exc) == (
        "METRIC_SOURCE_INACTIVE"
    )
else:
    raise AssertionError(
        "PHASE5_REAL_SOURCE_UNEXPECTEDLY_ACTIVE"
    )

print(
    "OPS006D1_WATCH_TIME_CONTRACT_PASS = True"
)
print(
    "OPS006D1_REAL_SOURCE_LIVE_VALIDATOR_PASS = True"
)
print(
    "OPS006D1_PHASE5_SOURCE_ISOLATION_PASS = True"
)
print(
    "OPS006D1_LIVE_METRIC_CONTRACT_TEST = PASS"
)
