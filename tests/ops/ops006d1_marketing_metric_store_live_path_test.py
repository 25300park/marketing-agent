from datetime import datetime, timezone
from pathlib import Path
import tempfile

from marketing_metric_store import (
    MarketingMetricStore,
)


with tempfile.TemporaryDirectory() as td:
    store = MarketingMetricStore(
        Path(td) / "metrics.db"
    )

    event = {
        "campaign_id":
            "OPS006D1",
        "channel":
            "FACEBOOK",
        "content_ref":
            "CONTENT-1",
        "metric_type":
            "clicks",
        "metric_value":
            5,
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
        "idempotency_key":
            "ops006d1-fixed-key",
    }

    first = (
        store.append_live_metric_event(
            dict(
                event
            )
        )
    )

    second = (
        store.append_live_metric_event(
            dict(
                event
            )
        )
    )

    assert (
        first[
            "metric_event_id"
        ]
        == second[
            "metric_event_id"
        ]
    )

    assert (
        first[
            "source_type"
        ]
        == "REAL"
    )

    try:
        store.append_metric_event(
            dict(
                event,
                idempotency_key=
                    "ops006d1-standard-path",
            )
        )
    except ValueError as exc:
        assert str(exc) == (
            "METRIC_SOURCE_INACTIVE"
        )
    else:
        raise AssertionError(
            "STANDARD_PHASE5_PATH_ACCEPTED_REAL"
        )

print(
    "OPS006D1_LIVE_STORE_PATH_PASS = True"
)
print(
    "OPS006D1_LIVE_STORE_IDEMPOTENCY_PASS = True"
)
print(
    "OPS006D1_STANDARD_PATH_REAL_REJECT_PASS = True"
)
print(
    "OPS006D1_LIVE_STORE_TEST = PASS"
)
