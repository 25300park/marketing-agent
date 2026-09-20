from datetime import datetime, timedelta, timezone
from pathlib import Path
import tempfile

from live_outcome_service import (
    LiveOutcomeService,
)
from live_outcome_store import (
    LiveOutcomeStore,
)


class FailingHandoff:
    def handoff(
        self,
        snapshot,
    ):
        raise RuntimeError(
            "EXPECTED_HANDOFF_FAILURE"
        )


ctx = {
    "provider":
        "FACEBOOK",
    "collection_mode":
        "MANUAL",
    "provider_object_id":
        "fb-handoff-failure",
    "receipt_provider_object_id":
        "fb-handoff-failure",
    "execution_id":
        "exec-failure",
    "receipt_id":
        "receipt-failure",
    "campaign_id":
        "campaign-failure",
    "content_id":
        "content-failure",
    "content_version":
        1,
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
        "provider:fb-handoff-failure",
    "supported_metrics": [
        "clicks",
    ],
    "raw_metrics": {
        "clicks": 1,
    },
}


with tempfile.TemporaryDirectory() as td:
    store = LiveOutcomeStore(
        Path(td) / "outcomes.db"
    )

    service = LiveOutcomeService(
        store,
        metric_handoff=
            FailingHandoff(),
    )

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
        == "FAILED"
    )

    assert len(
        store.snapshots()
    ) == 1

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
        == "FAILED"
    )

    assert len(
        store.snapshots()
    ) == 1

print(
    "OPS006D2_CANONICAL_SNAPSHOT_SURVIVES_HANDOFF_FAILURE_PASS = True"
)
print(
    "OPS006D2_HANDOFF_FAILURE_RETRY_AVAILABLE_PASS = True"
)
print(
    "OPS006D2_NO_DUPLICATE_OUTCOME_SNAPSHOT_PASS = True"
)
print(
    "OPS006D2_FAILURE_RECOVERY_TEST = PASS"
)
