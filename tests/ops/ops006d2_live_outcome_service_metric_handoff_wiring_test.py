from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile

from live_outcome_metric_handoff_service import (
    LiveOutcomeMetricHandoffService,
)
from live_outcome_service import (
    LiveOutcomeService,
)
from live_outcome_store import (
    LiveOutcomeStore,
)
from marketing_metric_store import (
    MarketingMetricStore,
)


def context():
    return {
        "provider":
            "FACEBOOK",
        "collection_mode":
            "MANUAL",
        "provider_object_id":
            "fb-ops006d2",
        "receipt_provider_object_id":
            "fb-ops006d2",
        "execution_id":
            "exec-ops006d2",
        "receipt_id":
            "receipt-ops006d2",
        "campaign_id":
            "campaign-ops006d2",
        "content_id":
            "content-ops006d2",
        "content_version":
            4,
        "channel":
            "FACEBOOK",
        "observed_at":
            (
                datetime.now(
                    timezone.utc
                )
                - timedelta(
                    minutes=2
                )
            ).isoformat(),
        "observation_window_start":
            "2026-09-20T00:00:00+00:00",
        "observation_window_end":
            "2026-09-20T23:59:59+00:00",
        "source_reference":
            "provider:fb-ops006d2",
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
            "spend": 10,
            "revenue": 20,
        },
    }


with tempfile.TemporaryDirectory() as td:
    outcome_store = LiveOutcomeStore(
        Path(td) / "outcomes.db"
    )

    metric_store = MarketingMetricStore(
        Path(td) / "metrics.db"
    )

    handoff = (
        LiveOutcomeMetricHandoffService(
            metric_store
        )
    )

    service = LiveOutcomeService(
        outcome_store,
        metric_handoff=handoff,
    )

    ctx = context()

    first = service.collect(
        dict(ctx)
    )

    assert (
        first["result"]
        == "PASS"
    )

    assert (
        first[
            "metric_handoff"
        ][
            "result"
        ]
        == "PASS"
    )

    assert (
        first[
            "metric_handoff"
        ][
            "event_count"
        ]
        == 13
    )

    rows = (
        metric_store
        .list_metric_events(
            campaign_id=
                "campaign-ops006d2"
        )
    )

    assert len(rows) == 13

    duplicate = service.collect(
        dict(ctx)
    )

    assert (
        duplicate["result"]
        == "DUPLICATE"
    )

    assert (
        duplicate[
            "metric_handoff"
        ][
            "result"
        ]
        == "PASS"
    )

    rows_after = (
        metric_store
        .list_metric_events(
            campaign_id=
                "campaign-ops006d2"
        )
    )

    assert len(
        rows_after
    ) == 13

    assert {
        row[
            "metric_event_id"
        ]
        for row
        in rows
    } == {
        row[
            "metric_event_id"
        ]
        for row
        in rows_after
    }

print(
    "OPS006D2_SUCCESSFUL_COLLECTION_HANDOFF_PASS = True"
)
print(
    "OPS006D2_13_EVENT_STORE_PASS = True"
)
print(
    "OPS006D2_DUPLICATE_RETRY_HANDOFF_PASS = True"
)
print(
    "OPS006D2_DOWNSTREAM_IDEMPOTENCY_PASS = True"
)
print(
    "OPS006D2_SERVICE_WIRING_TEST = PASS"
)
