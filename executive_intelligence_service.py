# -*- coding: utf-8 -*-
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone

from src.foundations.executive_intelligence_contracts import (
    validate_metric_definition,
    validate_metric_observation,
    validate_kpi_snapshot,
    validate_evidence_link,
    validate_readiness,
    validate_health_state,
    validate_freshness_state,
    validate_readiness_state,
)

from executive_intelligence_store import ExecutiveIntelligenceStore


FRESHNESS_FRESH_SECONDS = 24 * 60 * 60
FRESHNESS_STALE_SECONDS = 7 * 24 * 60 * 60


class ExecutiveIntelligenceService:
    def __init__(self, store=None):
        self.store = store or ExecutiveIntelligenceStore()

    # ---------------------------------------------------------
    # Metric Definition
    # ---------------------------------------------------------

    def register_metric_definition(self, definition):
        normalized = validate_metric_definition(definition)
        return self.store.save_metric_definition(normalized)

    # ---------------------------------------------------------
    # Metric Observation
    # ---------------------------------------------------------

    def record_metric_observation(self, observation):
        normalized = validate_metric_observation(observation)

        metric_id = normalized["metric_id"]

        if self.store.get_metric_definition(metric_id) is None:
            raise ValueError("METRIC_DEFINITION_NOT_FOUND")

        return self.store.save_observation(normalized)

    # ---------------------------------------------------------
    # Latest Observation
    # ---------------------------------------------------------

    def latest_observation(self, metric_id):
        observations = self.store.list_observations(metric_id)

        if not observations:
            return None

        def sort_key(item):
            parsed = self._parse_datetime(
                item.get("observed_at")
            )

            if parsed is None:
                return datetime.min.replace(
                    tzinfo=timezone.utc
                )

            return parsed

        observations.sort(
            key=sort_key,
            reverse=True,
        )

        return observations[0]

    # ---------------------------------------------------------
    # Health
    # ---------------------------------------------------------

    def evaluate_health(self, observation):
        if observation is None:
            return "UNKNOWN"

        quality = str(
            observation.get("quality") or ""
        ).strip().upper()

        if quality == "INVALID":
            return "CRITICAL"

        try:
            confidence = float(
                observation.get("confidence")
            )
        except (TypeError, ValueError):
            return "CRITICAL"

        if confidence < 0 or confidence > 1:
            return "CRITICAL"

        if confidence < 0.50:
            return "WARNING"

        if quality == "PARTIAL":
            return "WATCH"

        if confidence < 0.80:
            return "WATCH"

        if quality == "VALID":
            return "HEALTHY"

        return "UNKNOWN"

    # ---------------------------------------------------------
    # Freshness
    # ---------------------------------------------------------

    def evaluate_freshness(self, observed_at, *, now=None):
        observed = self._parse_datetime(observed_at)

        if observed is None:
            return "UNKNOWN"

        current = self._normalize_now(now)

        if observed > current:
            return "UNKNOWN"

        age_seconds = (
            current - observed
        ).total_seconds()

        if age_seconds <= FRESHNESS_FRESH_SECONDS:
            return "FRESH"

        if age_seconds <= FRESHNESS_STALE_SECONDS:
            return "STALE"

        return "EXPIRED"

    # ---------------------------------------------------------
    # Readiness
    # ---------------------------------------------------------

    def evaluate_readiness(
        self,
        health_state,
        freshness_state,
        *,
        has_observation=True,
    ):
        health = validate_health_state(
            health_state
        )

        freshness = validate_freshness_state(
            freshness_state
        )

        if not has_observation:
            readiness = "INCOMPLETE"
            reason = "NO_OBSERVATION"

        elif health == "CRITICAL":
            readiness = "BLOCKED"
            reason = "HEALTH_CRITICAL"

        elif freshness == "EXPIRED":
            readiness = "STALE"
            reason = "OBSERVATION_EXPIRED"

        elif health == "UNKNOWN":
            readiness = "UNKNOWN"
            reason = "HEALTH_UNKNOWN"

        elif freshness == "UNKNOWN":
            readiness = "UNKNOWN"
            reason = "FRESHNESS_UNKNOWN"

        elif health == "WARNING":
            readiness = "DEGRADED"
            reason = "HEALTH_WARNING"

        elif health == "WATCH":
            readiness = "DEGRADED"
            reason = "HEALTH_WATCH"

        elif freshness == "STALE":
            readiness = "DEGRADED"
            reason = "FRESHNESS_STALE"

        elif health == "HEALTHY" and freshness == "FRESH":
            readiness = "READY"
            reason = "READY_WITH_FRESH_VALID_DATA"

        else:
            readiness = "UNKNOWN"
            reason = "READINESS_UNRESOLVED"

        result = {
            "readiness": readiness,
            "reason": reason,
            "evaluated_at": self._normalize_now(
                None
            ).isoformat(),
        }

        return validate_readiness(result)

    # ---------------------------------------------------------
    # KPI Snapshot
    # ---------------------------------------------------------

    def build_kpi_snapshot(
        self,
        metric_id,
        *,
        now=None,
    ):
        definition = self.store.get_metric_definition(
            metric_id
        )

        if definition is None:
            raise ValueError("METRIC_DEFINITION_NOT_FOUND")

        observation = self.latest_observation(
            metric_id
        )

        if observation is None:
            raise ValueError("NO_OBSERVATION")

        health = self.evaluate_health(
            observation
        )

        freshness = self.evaluate_freshness(
            observation.get("observed_at"),
            now=now,
        )

        readiness = self.evaluate_readiness(
            health,
            freshness,
            has_observation=True,
        )

        snapshot_id = self._snapshot_id(
            metric_id,
            observation,
            health,
            freshness,
        )

        snapshot = {
            "snapshot_id": snapshot_id,
            "metric_id": metric_id,
            "metric_value": float(
                observation["metric_value"]
            ),
            "health_state": health,
            "freshness": freshness,
            "observed_at": str(
                observation["observed_at"]
            ).strip(),
        }

        normalized = validate_kpi_snapshot(
            snapshot
        )

        normalized["readiness"] = readiness[
            "readiness"
        ]
        normalized["reason"] = readiness[
            "reason"
        ]
        normalized["evaluated_at"] = readiness[
            "evaluated_at"
        ]

        self.store.save_snapshot(normalized)
        self.store.save_readiness(
            metric_id,
            readiness,
        )

        return normalized

    # ---------------------------------------------------------
    # Executive Snapshot
    # ---------------------------------------------------------

    def build_executive_snapshot(
        self,
        metric_id,
        *,
        now=None,
    ):
        if self.store.get_metric_definition(
            metric_id
        ) is None:
            return {
                "metric_id": metric_id,
                "readiness": "INCOMPLETE",
                "reason": "NO_OBSERVATION",
                "evaluated_at": self._normalize_now(
                    now
                ).isoformat(),
            }

        observation = self.latest_observation(
            metric_id
        )

        if observation is None:
            return {
                "metric_id": metric_id,
                "readiness": "INCOMPLETE",
                "reason": "NO_OBSERVATION",
                "evaluated_at": self._normalize_now(
                    now
                ).isoformat(),
            }

        return self.build_kpi_snapshot(
            metric_id,
            now=now,
        )

    # ---------------------------------------------------------
    # Evidence
    # ---------------------------------------------------------

    def link_evidence(self, evidence):
        normalized = validate_evidence_link(
            evidence
        )
        return self.store.save_evidence_link(
            normalized
        )

    # ---------------------------------------------------------
    # Helpers
    # ---------------------------------------------------------

    @staticmethod
    def _parse_datetime(value):
        if value is None:
            return None

        text = str(value).strip()

        if not text:
            return None

        try:
            parsed = datetime.fromisoformat(
                text.replace("Z", "+00:00")
            )
        except ValueError:
            return None

        if parsed.tzinfo is None:
            parsed = parsed.replace(
                tzinfo=timezone.utc
            )

        return parsed.astimezone(timezone.utc)

    @classmethod
    def _normalize_now(cls, value):
        if value is None:
            return datetime.now(timezone.utc)

        parsed = cls._parse_datetime(value)

        if parsed is None:
            raise ValueError(
                "EVALUATION_TIME_INVALID"
            )

        return parsed

    @staticmethod
    def _snapshot_id(
        metric_id,
        observation,
        health,
        freshness,
    ):
        payload = {
            "metric_id": metric_id,
            "observation_id": observation[
                "observation_id"
            ],
            "metric_value": float(
                observation["metric_value"]
            ),
            "observed_at": str(
                observation["observed_at"]
            ),
            "health_state": health,
            "freshness": freshness,
        }

        canonical = json.dumps(
            payload,
            sort_keys=True,
            separators=(",", ":"),
        )

        return hashlib.sha256(
            canonical.encode("utf-8")
        ).hexdigest()
