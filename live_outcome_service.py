import uuid

from src.foundations.live_outcome_contracts import (
    COLLECTION_MODES,
    PROVIDERS,
)

from live_outcome_normalizer import (
    CANONICAL_METRICS,
    canonical_metric_name,
    canonicalize_raw_metrics,
    canonicalize_support,
    fingerprint,
    freshness,
    normalize_metrics,
    payload_hash,
    secret_safe,
    validate_observed_at,
)


DEFAULT_SUPPORT = {
    "WORDPRESS": {
        "views",
        "clicks",
        "inquiries",
        "leads",
        "qualified_leads",
        "appointments",
        "conversions",
        "revenue",
    },
    "FACEBOOK": {
        "impressions",
        "reach",
        "engagements",
        "reactions",
        "comments",
        "shares",
        "clicks",
        "views",
        "inquiries",
        "leads",
        "qualified_leads",
        "appointments",
        "conversions",
        "spend",
        "revenue",
    },
    "INSTAGRAM": {
        "impressions",
        "reach",
        "engagements",
        "likes",
        "comments",
        "shares",
        "saves",
        "views",
        "clicks",
        "inquiries",
        "leads",
        "qualified_leads",
        "appointments",
        "conversions",
        "spend",
        "revenue",
    },
    "TELEGRAM": {
        "views",
        "engagements",
        "reactions",
        "shares",
        "clicks",
        "inquiries",
        "leads",
        "qualified_leads",
        "appointments",
        "conversions",
        "revenue",
    },
    "YOUTUBE": {
        "impressions",
        "views",
        "engagements",
        "likes",
        "comments",
        "shares",
        "clicks",
        "watch_time",
        "inquiries",
        "leads",
        "conversions",
        "spend",
        "revenue",
    },
    "TIKTOK": {
        "impressions",
        "reach",
        "views",
        "engagements",
        "likes",
        "comments",
        "shares",
        "clicks",
        "watch_time",
        "inquiries",
        "leads",
        "conversions",
        "spend",
        "revenue",
    },
}


class LiveOutcomeService:
    def __init__(
        self,
        store,
        metric_handoff=None,
    ):
        self.store = store
        self.metric_handoff = metric_handoff

    def _handoff_snapshot(
        self,
        snapshot,
    ):
        if self.metric_handoff is None:
            return {
                "result": "NOT_CONFIGURED",
                "event_count": 0,
            }

        try:
            return self.metric_handoff.handoff(
                snapshot
            )
        except Exception as exc:
            provider = str(
                snapshot.get(
                    "provider"
                )
                or ""
            )

            self.store.append_event(
                "OUTCOME_METRIC_HANDOFF_FAILED",
                provider,
                {
                    "snapshot":
                        snapshot.get(
                            "outcome_snapshot_id"
                        ),
                    "fingerprint":
                        snapshot.get(
                            "fingerprint"
                        ),
                    "error_code":
                        type(exc).__name__,
                },
            )

            return {
                "result": "FAILED",
                "event_count": 0,
                "error_code":
                    type(exc).__name__,
                "error":
                    str(exc),
            }

    @staticmethod
    def _support_for(
        provider,
        ctx,
    ):
        explicit = ctx.get(
            "supported_metrics"
        )

        if explicit is not None:
            return canonicalize_support(
                explicit
            )

        return canonicalize_support(
            DEFAULT_SUPPORT.get(
                provider,
                set(),
            )
        )

    def collect(
        self,
        ctx,
    ):
        if not isinstance(
            ctx,
            dict,
        ):
            return {
                "result": "BLOCKED",
                "reason": "COLLECTION_CONTEXT_INVALID",
            }

        if not secret_safe(
            ctx
        ):
            return {
                "result": "BLOCKED",
                "reason": "SECRET_UNSAFE",
            }

        provider = str(
            ctx.get(
                "provider",
                "",
            )
        ).upper()

        if provider not in PROVIDERS:
            return {
                "result": "BLOCKED",
                "reason": "UNSUPPORTED_PROVIDER",
            }

        mode = ctx.get(
            "collection_mode",
            "MANUAL",
        )

        if mode not in COLLECTION_MODES:
            return {
                "result": "BLOCKED",
                "reason": "INVALID_COLLECTION_MODE",
            }

        historical = (
            mode == "BACKFILL"
        )

        lineage = (
            "HISTORICAL_IMPORTED"
            if historical
            else "LIVE_EXECUTION_BOUND"
        )

        if not historical:
            if not all(
                ctx.get(k)
                for k
                in (
                    "provider_object_id",
                    "execution_id",
                    "receipt_id",
                )
            ):
                return {
                    "result": "BLOCKED",
                    "reason": "OUTCOME_OBJECT_BINDING_INVALID",
                }

            if (
                ctx.get(
                    "receipt_provider_object_id"
                )
                not in (
                    None,
                    ctx.get(
                        "provider_object_id"
                    ),
                )
            ):
                return {
                    "result": "BLOCKED",
                    "reason": "OUTCOME_OBJECT_BINDING_INVALID",
                }

        if (
            ctx.get(
                "approved_payload_hash"
            )
            is not None
            and ctx.get(
                "payload_hash"
            )
            != ctx.get(
                "approved_payload_hash"
            )
        ):
            return {
                "result": "BLOCKED",
                "reason": "OUTCOME_CONTENT_DRIFT",
            }

        if (
            ctx.get(
                "approved_asset_hash"
            )
            is not None
            and ctx.get(
                "asset_hash"
            )
            != ctx.get(
                "approved_asset_hash"
            )
        ):
            return {
                "result": "BLOCKED",
                "reason": "OUTCOME_CONTENT_DRIFT",
            }

        raw = ctx.get(
            "raw_metrics"
        )

        if not isinstance(
            raw,
            dict,
        ):
            return {
                "result": "BLOCKED",
                "reason": "RAW_METRICS_INVALID",
            }

        try:
            canonical_raw = (
                canonicalize_raw_metrics(
                    raw
                )
            )

            support = self._support_for(
                provider,
                ctx,
            )

        except ValueError as exc:
            return {
                "result": "BLOCKED",
                "reason": str(exc),
            }

        observed = ctx.get(
            "observed_at"
        )

        try:
            observed_dt = (
                validate_observed_at(
                    observed
                )
            )
        except ValueError as exc:
            return {
                "result": "BLOCKED",
                "reason": str(exc),
            }

        observed = observed_dt.isoformat()

        try:
            metrics = normalize_metrics(
                canonical_raw,
                support,
                ctx.get(
                    "provenance",
                    "DIRECT_PROVIDER",
                ),
            )
        except ValueError as exc:
            return {
                "result": "BLOCKED",
                "reason": str(exc),
            }

        invalid_metrics = [
            name
            for name, value
            in metrics.items()
            if value.get("state")
            == "INVALID"
        ]

        if invalid_metrics:
            return {
                "result": "BLOCKED",
                "reason": "INVALID_METRIC_VALUE",
                "metrics": sorted(
                    invalid_metrics
                ),
                "snapshot": {
                    "version":
                        "LIVE_OUTCOME_DATA_FOUNDATION/v1",
                    "collector_contract_version":
                        "OPS006_PERFORMANCE_COLLECTOR_CONTRACT_V1",
                    "provider":
                        provider,
                    "quality":
                        "INVALID",
                    "data_quality":
                        "INVALID",
                    "metrics":
                        metrics,
                    "persisted":
                        False,
                    "external_publish_performed":
                        False,
                    "attribution_performed":
                        False,
                    "optimization_authority":
                        False,
                    "publishing_authority":
                        False,
                    "budget_authority":
                        False,
                    "experiment_authority":
                        False,
                    "provider_network_performed":
                        False,
                },
            }

        fp = fingerprint(
            provider,
            ctx.get(
                "provider_object_id"
            ),
            ctx.get(
                "observation_window_start"
            ),
            ctx.get(
                "observation_window_end"
            ),
            ctx.get(
                "source_reference"
            ),
            campaign_id=ctx.get(
                "campaign_id"
            ),
            content_id=ctx.get(
                "content_id"
            ),
            content_version=ctx.get(
                "content_version"
            ),
            observed_at=observed,
            metric_payload=canonical_raw,
        )

        quality = (
            "PARTIAL"
            if any(
                value.get("state")
                in (
                    "UNAVAILABLE",
                    "PARTIAL",
                )
                for value
                in metrics.values()
            )
            else "COMPLETE"
        )

        row = dict(
            ctx
        )

        raw_provider_payload = row.pop(
            "raw_provider_payload",
            None,
        )

        if raw_provider_payload is not None:
            if not secret_safe(
                raw_provider_payload
            ):
                return {
                    "result": "BLOCKED",
                    "reason": "SECRET_UNSAFE",
                }

            row[
                "raw_provider_payload_hash"
            ] = payload_hash(
                raw_provider_payload
            )

        row["raw_metrics"] = canonical_raw
        row["supported_metrics"] = sorted(
            support
        )

        row.update(
            outcome_snapshot_id=
                str(
                    uuid.uuid4()
                ),
            version=
                "LIVE_OUTCOME_DATA_FOUNDATION/v1",
            collector_contract_version=
                "OPS006_PERFORMANCE_COLLECTOR_CONTRACT_V1",
            provider=
                provider,
            lineage_type=
                lineage,
            historical=
                historical,
            observed_at=
                observed,
            freshness=
                freshness(
                    observed
                ),
            data_quality=
                quality,
            quality=
                quality,
            metrics=
                metrics,
            fingerprint=
                fp,
            external_publish_performed=
                False,
            attribution_performed=
                False,
            optimization_authority=
                False,
            publishing_authority=
                False,
            budget_authority=
                False,
            experiment_authority=
                False,
            provider_network_performed=
                False,
        )

        previous = [
            item
            for item
            in self.store.snapshots(
                provider
            )
            if (
                item.get(
                    "provider_object_id"
                )
                == ctx.get(
                    "provider_object_id"
                )
            )
        ]

        regress = []

        monotonic = {
            "impressions",
            "reach",
            "views",
            "engagements",
            "likes",
            "reactions",
            "comments",
            "shares",
            "saves",
            "clicks",
            "watch_time",
            "inquiries",
            "leads",
            "qualified_leads",
            "appointments",
            "conversions",
            "revenue",
        }

        if previous:
            prior_metrics = (
                previous[-1]
                .get(
                    "metrics",
                    {},
                )
            )

            for name, value in metrics.items():
                prior_value = (
                    prior_metrics
                    .get(
                        name,
                        {},
                    )
                    .get(
                        "value"
                    )
                )

                new_value = value.get(
                    "value"
                )

                if (
                    isinstance(
                        prior_value,
                        (int, float),
                    )
                    and isinstance(
                        new_value,
                        (int, float),
                    )
                    and new_value
                    < prior_value
                    and name
                    in monotonic
                ):
                    regress.append(
                        name
                    )

        row[
            "counter_regressions"
        ] = regress

        created = (
            self.store
            .append_snapshot(
                row
            )
        )

        if not created:
            existing = (
                self.store
                .snapshot_by_fingerprint(
                    fp
                )
            )

            metric_handoff = (
                self._handoff_snapshot(
                    existing
                )
                if existing
                else {
                    "result": "SOURCE_SNAPSHOT_NOT_FOUND",
                    "event_count": 0,
                }
            )

            return {
                "result": "DUPLICATE",
                "reason": "DUPLICATE_OUTCOME_OBSERVATION",
                "fingerprint": fp,
                "metric_handoff":
                    metric_handoff,
            }

        if regress:
            self.store.append_event(
                "OUTCOME_COUNTER_REGRESSION_DETECTED",
                provider,
                {
                    "metrics":
                        regress,
                    "snapshot":
                        row[
                            "outcome_snapshot_id"
                        ],
                },
            )

        self.store.append_event(
            "OUTCOME_SNAPSHOT_CREATED",
            provider,
            {
                "snapshot":
                    row[
                        "outcome_snapshot_id"
                    ],
                "historical":
                    historical,
            },
        )

        metric_handoff = (
            self._handoff_snapshot(
                row
            )
        )

        return {
            "result": "PASS",
            "snapshot": row,
            "metric_handoff":
                metric_handoff,
        }

    def record_conversion(
        self,
        row,
    ):
        self.store.append_conversion(
            row
        )

        return {
            "result": "PASS"
        }

    def read_model(
        self,
    ):
        rows = self.store.snapshots()
        latest = {}

        for row in rows:
            latest[
                (
                    row["provider"],
                    row.get(
                        "provider_object_id"
                    ),
                )
            ] = row

        return {
            "tracked_objects":
                len(
                    latest
                ),
            "providers": {
                provider:
                    sum(
                        1
                        for (
                            current_provider,
                            _,
                        ), value
                        in latest.items()
                        if current_provider
                        == provider
                    )
                for provider
                in PROVIDERS
            },
            "snapshots":
                list(
                    latest.values()
                ),
        }
