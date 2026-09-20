import hashlib

from src.foundations.marketing_metric_contracts import (
    LIVE_OUTCOME_METRIC_TYPES,
)


QUALITY_MAP = {
    "COMPLETE": "VALID",
    "VALID": "VALID",
    "PARTIAL": "PARTIAL",
    "INVALID": "INVALID",
}

SOURCE_TYPE_MAP = {
    "LIVE_EXECUTION_BOUND": "REAL",
    "HISTORICAL_IMPORTED": "IMPORTED",
}


class LiveOutcomeMetricHandoffService:
    def __init__(
        self,
        metric_store,
    ):
        self.metric_store = metric_store

    @staticmethod
    def _idempotency_key(
        snapshot,
        metric_type,
    ):
        raw = "|".join(
            [
                "LIVE_OUTCOME",
                str(
                    snapshot.get(
                        "fingerprint"
                    )
                    or ""
                ),
                str(
                    metric_type
                    or ""
                ),
            ]
        )

        return hashlib.sha256(
            raw.encode(
                "utf-8"
            )
        ).hexdigest()

    @staticmethod
    def _source_type(
        snapshot,
    ):
        lineage = str(
            snapshot.get(
                "lineage_type"
            )
            or ""
        ).upper()

        source_type = (
            SOURCE_TYPE_MAP.get(
                lineage
            )
        )

        if not source_type:
            raise ValueError(
                "LIVE_OUTCOME_LINEAGE_UNSUPPORTED"
            )

        return source_type

    @staticmethod
    def _quality(
        snapshot,
    ):
        quality = str(
            snapshot.get(
                "quality"
            )
            or snapshot.get(
                "data_quality"
            )
            or ""
        ).upper()

        return QUALITY_MAP.get(
            quality,
            "PARTIAL",
        )

    @staticmethod
    def _channel(
        snapshot,
    ):
        channel = str(
            snapshot.get(
                "channel"
            )
            or snapshot.get(
                "provider"
            )
            or ""
        ).upper()

        if not channel:
            raise ValueError(
                "LIVE_OUTCOME_CHANNEL_REQUIRED"
            )

        return channel

    def build_events(
        self,
        snapshot,
    ):
        if not isinstance(
            snapshot,
            dict,
        ):
            raise ValueError(
                "LIVE_OUTCOME_SNAPSHOT_INVALID"
            )

        campaign_id = str(
            snapshot.get(
                "campaign_id"
            )
            or ""
        ).strip()

        if not campaign_id:
            raise ValueError(
                "LIVE_OUTCOME_CAMPAIGN_ID_REQUIRED"
            )

        observed_at = str(
            snapshot.get(
                "observed_at"
            )
            or ""
        ).strip()

        if not observed_at:
            raise ValueError(
                "LIVE_OUTCOME_OBSERVED_AT_REQUIRED"
            )

        fingerprint = str(
            snapshot.get(
                "fingerprint"
            )
            or ""
        ).strip()

        if not fingerprint:
            raise ValueError(
                "LIVE_OUTCOME_FINGERPRINT_REQUIRED"
            )

        content_ref = str(
            snapshot.get(
                "content_id"
            )
            or snapshot.get(
                "provider_object_id"
            )
            or ""
        )

        source_ref = (
            "live_outcome:"
            + str(
                snapshot.get(
                    "outcome_snapshot_id"
                )
                or fingerprint
            )
        )

        source_type = self._source_type(
            snapshot
        )

        channel = self._channel(
            snapshot
        )

        quality = self._quality(
            snapshot
        )

        try:
            confidence = float(
                snapshot.get(
                    "confidence",
                    1.0,
                )
            )
        except (
            TypeError,
            ValueError,
        ):
            confidence = 1.0

        confidence = max(
            0.0,
            min(
                1.0,
                confidence,
            ),
        )

        metrics = snapshot.get(
            "metrics"
        ) or {}

        events = []

        for metric_type in LIVE_OUTCOME_METRIC_TYPES:
            item = (
                metrics.get(
                    metric_type
                )
                or {}
            )

            if (
                item.get(
                    "state"
                )
                != "AVAILABLE"
            ):
                continue

            value = item.get(
                "value"
            )

            if value is None:
                continue

            events.append(
                {
                    "campaign_id":
                        campaign_id,
                    "channel":
                        channel,
                    "content_ref":
                        content_ref,
                    "metric_type":
                        metric_type,
                    "metric_value":
                        value,
                    "occurred_at":
                        observed_at,
                    "source_type":
                        source_type,
                    "source_ref":
                        source_ref,
                    "simulation_run_id":
                        "",
                    "confidence":
                        confidence,
                    "quality":
                        quality,
                    "idempotency_key":
                        self._idempotency_key(
                            snapshot,
                            metric_type,
                        ),
                }
            )

        return events

    def handoff(
        self,
        snapshot,
    ):
        events = self.build_events(
            snapshot
        )

        stored = []

        for event in events:
            stored.append(
                self.metric_store
                .append_live_metric_event(
                    event
                )
            )

        return {
            "result":
                "PASS",
            "source_snapshot_id":
                snapshot.get(
                    "outcome_snapshot_id"
                ),
            "source_fingerprint":
                snapshot.get(
                    "fingerprint"
                ),
            "event_count":
                len(
                    stored
                ),
            "events":
                stored,
            "publishing_authority":
                False,
            "optimization_authority":
                False,
            "budget_authority":
                False,
            "provider_network_performed":
                False,
        }
