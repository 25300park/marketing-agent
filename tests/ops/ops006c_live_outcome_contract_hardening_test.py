from datetime import datetime, timedelta, timezone

from src.foundations.live_outcome_contracts import (
    METRICS,
)

from live_outcome_normalizer import (
    CANONICAL_METRICS,
    fingerprint,
    normalize_metrics,
    payload_hash,
    validate_observed_at,
)


required = {
    "impressions",
    "reach",
    "views",
    "engagements",
    "clicks",
    "watch_time",
    "inquiries",
    "leads",
    "qualified_leads",
    "appointments",
    "conversions",
    "spend",
    "revenue",
}

assert required <= set(
    METRICS
)

assert required <= set(
    CANONICAL_METRICS
)

raw = {
    "impressions": 100,
    "reach": 80,
    "views": 70,
    "engagements": 8,
    "clicks": 5,
    "watch_time": 120,
    "inquiries": 3,
    "leads": 2,
    "qualified_leads": 1,
    "appointments": 1,
    "conversions": 1,
    "cost": 10,
    "revenue": 20,
}

normalized = normalize_metrics(
    raw,
    support=required,
)

for metric in required:
    assert (
        normalized[metric][
            "state"
        ]
        == "AVAILABLE"
    )

assert (
    normalized["spend"]["value"]
    == 10
)

try:
    normalize_metrics(
        {
            "unknown_metric": 1,
        }
    )
except ValueError as exc:
    assert str(exc).startswith(
        "UNKNOWN_METRIC:"
    )
else:
    raise AssertionError(
        "UNKNOWN_METRIC_NOT_REJECTED"
    )

invalid = normalize_metrics(
    {
        "clicks": -1,
    },
    support={"clicks"},
)

assert (
    invalid["clicks"]["state"]
    == "INVALID"
)

now = datetime.now(
    timezone.utc
)

valid_time = (
    now - timedelta(
        minutes=5
    )
).isoformat()

validate_observed_at(
    valid_time,
    now=now,
)

try:
    validate_observed_at(
        (
            now
            + timedelta(
                hours=1
            )
        ).isoformat(),
        now=now,
    )
except ValueError as exc:
    assert str(exc) == (
        "OBSERVED_AT_IN_FUTURE"
    )
else:
    raise AssertionError(
        "FUTURE_OBSERVATION_NOT_REJECTED"
    )

base_kwargs = dict(
    provider="FACEBOOK",
    provider_object_id="obj-1",
    window_start="w1",
    window_end="w2",
    source_reference="ref-1",
    campaign_id="c1",
    content_id="x1",
    content_version=1,
    observed_at=valid_time,
)

fp1 = fingerprint(
    **base_kwargs,
    metric_payload={
        "clicks": 1,
    },
)

fp2 = fingerprint(
    **base_kwargs,
    metric_payload={
        "clicks": 2,
    },
)

assert fp1 != fp2

assert len(
    payload_hash(
        {
            "safe": "value",
        }
    )
) == 64

print(
    "OPS006C_CANONICAL_METRIC_CONTRACT_PASS = True"
)
print(
    "OPS006C_COST_TO_SPEND_ALIAS_PASS = True"
)
print(
    "OPS006C_UNKNOWN_METRIC_REJECT_PASS = True"
)
print(
    "OPS006C_NEGATIVE_METRIC_INVALID_PASS = True"
)
print(
    "OPS006C_FUTURE_OBSERVATION_REJECT_PASS = True"
)
print(
    "OPS006C_FINGERPRINT_METRIC_BINDING_PASS = True"
)
print(
    "OPS006C_PAYLOAD_HASH_PASS = True"
)
print(
    "OPS006C_CONTRACT_HARDENING_TEST = PASS"
)
