from pathlib import Path
import tempfile

from live_outcome_metric_handoff_service import (
    LiveOutcomeMetricHandoffService,
)
from marketing_metric_store import (
    MarketingMetricStore,
)


def metric(
    value,
):
    return {
        "value": value,
        "state": "AVAILABLE",
        "provenance": "DIRECT_PROVIDER",
    }


with tempfile.TemporaryDirectory() as td:
    store = MarketingMetricStore(
        Path(td) / "metrics.db"
    )

    service = (
        LiveOutcomeMetricHandoffService(
            store
        )
    )

    snapshot = {
        "outcome_snapshot_id":
            "snapshot-1",
        "fingerprint":
            "fingerprint-1",
        "provider":
            "FACEBOOK",
        "provider_object_id":
            "fb-post-1",
        "campaign_id":
            "campaign-1",
        "content_id":
            "content-1",
        "content_version":
            3,
        "lineage_type":
            "LIVE_EXECUTION_BOUND",
        "observed_at":
            "2026-09-20T10:00:00+00:00",
        "quality":
            "COMPLETE",
        "metrics": {
            "impressions":
                metric(100),
            "reach":
                metric(80),
            "views":
                metric(70),
            "engagements":
                metric(8),
            "clicks":
                metric(5),
            "watch_time":
                metric(120),
            "inquiries":
                metric(3),
            "leads":
                metric(2),
            "qualified_leads":
                metric(1),
            "appointments":
                metric(1),
            "conversions":
                metric(1),
            "spend":
                metric(10),
            "revenue":
                metric(20),
            "comments": {
                "value": 4,
                "state": "AVAILABLE",
                "provenance":
                    "DIRECT_PROVIDER",
            },
        },
    }

    built = service.build_events(
        snapshot
    )

    assert len(
        built
    ) == 13

    assert {
        item[
            "metric_type"
        ]
        for item
        in built
    } == {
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

    assert all(
        item[
            "source_type"
        ]
        == "REAL"
        for item
        in built
    )

    first = service.handoff(
        snapshot
    )

    second = service.handoff(
        snapshot
    )

    assert (
        first[
            "event_count"
        ]
        == 13
    )

    assert (
        second[
            "event_count"
        ]
        == 13
    )

    rows = (
        store.list_metric_events(
            campaign_id=
                "campaign-1"
        )
    )

    assert len(
        rows
    ) == 13

    assert all(
        row[
            "source_type"
        ]
        == "REAL"
        for row
        in rows
    )

    assert (
        first[
            "provider_network_performed"
        ]
        is False
    )

    assert (
        first[
            "publishing_authority"
        ]
        is False
    )

    historical = dict(
        snapshot,
        outcome_snapshot_id=
            "snapshot-backfill",
        fingerprint=
            "fingerprint-backfill",
        lineage_type=
            "HISTORICAL_IMPORTED",
        observed_at=
            "2026-09-19T10:00:00+00:00",
    )

    historical_events = (
        service.build_events(
            historical
        )
    )

    assert all(
        item[
            "source_type"
        ]
        == "IMPORTED"
        for item
        in historical_events
    )

print(
    "OPS006D1_ALL_13_METRICS_HANDOFF_PASS = True"
)
print(
    "OPS006D1_PROVIDER_SPECIFIC_METRICS_EXCLUDED_PASS = True"
)
print(
    "OPS006D1_REAL_SOURCE_MAPPING_PASS = True"
)
print(
    "OPS006D1_IMPORTED_BACKFILL_MAPPING_PASS = True"
)
print(
    "OPS006D1_HANDOFF_IDEMPOTENCY_PASS = True"
)
print(
    "OPS006D1_NO_PROVIDER_NETWORK_PASS = True"
)
print(
    "OPS006D1_NO_AUTHORITY_PASS = True"
)
print(
    "OPS006D1_HANDOFF_TEST = PASS"
)
