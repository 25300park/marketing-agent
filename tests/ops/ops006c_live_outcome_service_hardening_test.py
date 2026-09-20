from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile

from live_outcome_service import (
    LiveOutcomeService,
)
from live_outcome_store import (
    LiveOutcomeStore,
)


def context():
    observed = (
        datetime.now(
            timezone.utc
        )
        - timedelta(
            minutes=2
        )
    ).isoformat()

    return {
        "provider":
            "FACEBOOK",
        "collection_mode":
            "MANUAL",
        "provider_object_id":
            "fb-object-1",
        "receipt_provider_object_id":
            "fb-object-1",
        "execution_id":
            "exec-1",
        "receipt_id":
            "receipt-1",
        "campaign_id":
            "campaign-1",
        "content_id":
            "content-1",
        "content_version":
            3,
        "observed_at":
            observed,
        "observation_window_start":
            "2026-09-20T00:00:00+00:00",
        "observation_window_end":
            "2026-09-20T23:59:59+00:00",
        "source_reference":
            "provider:fb-object-1",
        "supported_metrics": [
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
        ],
        "raw_metrics": {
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
        },
        "raw_provider_payload": {
            "safe_provider_field":
                "safe-value",
        },
    }


with tempfile.TemporaryDirectory() as td:
    store = LiveOutcomeStore(
        Path(td) / "outcomes.db"
    )

    service = LiveOutcomeService(
        store
    )

    original_context = context()

    first = service.collect(
        dict(
            original_context
        )
    )

    assert (
        first["result"]
        == "PASS"
    )

    snapshot = first[
        "snapshot"
    ]

    assert (
        snapshot["version"]
        == "LIVE_OUTCOME_DATA_FOUNDATION/v1"
    )

    assert (
        snapshot[
            "collector_contract_version"
        ]
        == "OPS006_PERFORMANCE_COLLECTOR_CONTRACT_V1"
    )

    assert (
        snapshot[
            "content_version"
        ]
        == 3
    )

    assert (
        snapshot[
            "metrics"
        ][
            "spend"
        ][
            "value"
        ]
        == 10
    )

    assert (
        "raw_provider_payload"
        not in snapshot
    )

    assert len(
        snapshot[
            "raw_provider_payload_hash"
        ]
    ) == 64

    assert (
        snapshot[
            "provider_network_performed"
        ]
        is False
    )

    assert (
        snapshot[
            "publishing_authority"
        ]
        is False
    )

    assert (
        snapshot[
            "optimization_authority"
        ]
        is False
    )

    duplicate = service.collect(
        dict(
            original_context
        )
    )

    assert (
        duplicate["result"]
        == "DUPLICATE"
    )

    bad = context()
    bad[
        "provider_object_id"
    ] = "fb-object-negative"

    bad[
        "receipt_provider_object_id"
    ] = "fb-object-negative"

    bad[
        "raw_metrics"
    ] = {
        "clicks": -1,
    }

    bad[
        "supported_metrics"
    ] = [
        "clicks",
    ]

    invalid = service.collect(
        bad
    )

    assert (
        invalid["result"]
        == "BLOCKED"
    )

    assert (
        invalid["reason"]
        == "INVALID_METRIC_VALUE"
    )

    unknown = context()
    unknown[
        "provider_object_id"
    ] = "fb-object-unknown"

    unknown[
        "receipt_provider_object_id"
    ] = "fb-object-unknown"

    unknown[
        "raw_metrics"
    ] = {
        "mystery_metric": 1,
    }

    blocked_unknown = (
        service.collect(
            unknown
        )
    )

    assert (
        blocked_unknown["result"]
        == "BLOCKED"
    )

    assert (
        blocked_unknown[
            "reason"
        ].startswith(
            "UNKNOWN_METRIC:"
        )
    )

    future = context()
    future[
        "provider_object_id"
    ] = "fb-object-future"

    future[
        "receipt_provider_object_id"
    ] = "fb-object-future"

    future["observed_at"] = (
        datetime.now(
            timezone.utc
        )
        + timedelta(
            hours=1
        )
    ).isoformat()

    blocked_future = (
        service.collect(
            future
        )
    )

    assert (
        blocked_future["result"]
        == "BLOCKED"
    )

    assert (
        blocked_future["reason"]
        == "OBSERVED_AT_IN_FUTURE"
    )

    missing_time = context()
    missing_time[
        "provider_object_id"
    ] = "fb-object-no-time"

    missing_time[
        "receipt_provider_object_id"
    ] = "fb-object-no-time"

    missing_time.pop(
        "observed_at"
    )

    blocked_missing = (
        service.collect(
            missing_time
        )
    )

    assert (
        blocked_missing["result"]
        == "BLOCKED"
    )

    assert (
        blocked_missing["reason"]
        == "OBSERVED_AT_REQUIRED"
    )

print(
    "OPS006C_SERVICE_ALL_METRICS_PASS = True"
)
print(
    "OPS006C_CONTENT_VERSION_JSON_PAYLOAD_PASS = True"
)
print(
    "OPS006C_RAW_PROVIDER_PAYLOAD_HASH_ONLY_PASS = True"
)
print(
    "OPS006C_DUPLICATE_WRITE_GUARD_PASS = True"
)
print(
    "OPS006C_NEGATIVE_METRIC_REJECT_PASS = True"
)
print(
    "OPS006C_UNKNOWN_METRIC_BLOCK_PASS = True"
)
print(
    "OPS006C_OBSERVED_AT_REQUIRED_PASS = True"
)
print(
    "OPS006C_FUTURE_OBSERVED_AT_BLOCK_PASS = True"
)
print(
    "OPS006C_NO_PROVIDER_NETWORK_PASS = True"
)
print(
    "OPS006C_NO_AUTHORITY_PASS = True"
)
print(
    "OPS006C_SERVICE_HARDENING_TEST = PASS"
)
