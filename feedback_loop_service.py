# -*- coding: utf-8 -*-
from __future__ import annotations

import hashlib
import json
from collections import defaultdict


CONTRACT_VERSION = "OPS007_FEEDBACK_LOOP_CONTRACT_V1"


class FeedbackLoopService:
    def __init__(
        self,
        *,
        metric_store,
        intelligence_service,
        performance_service,
        learning_service,
        recommendation_service,
    ):
        self.metric_store = metric_store
        self.intelligence_service = intelligence_service
        self.performance_service = performance_service
        self.learning_service = learning_service
        self.recommendation_service = recommendation_service

    @staticmethod
    def _stable(value):
        return json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            default=str,
        )

    @classmethod
    def _hash(cls, value):
        return hashlib.sha256(
            cls._stable(value).encode("utf-8")
        ).hexdigest()

    @staticmethod
    def _source_types(events):
        return sorted(
            {
                str(event.get("source_type") or "").upper()
                for event in events
                if str(event.get("source_type") or "").strip()
            }
        )

    @staticmethod
    def _primary_source_type(source_types):
        values = list(source_types or [])
        if not values:
            return "SIMULATED"
        if len(values) == 1:
            return values[0]
        if "REAL" in values:
            return "REAL"
        if "IMPORTED" in values:
            return "IMPORTED"
        if "DERIVED" in values:
            return "DERIVED"
        return "SIMULATED"

    @classmethod
    def _fingerprint(cls, campaign_id, events):
        keys = (
            "metric_event_id",
            "campaign_id",
            "channel",
            "content_ref",
            "metric_type",
            "metric_value",
            "occurred_at",
            "source_type",
            "source_ref",
            "quality",
            "confidence",
            "idempotency_key",
        )
        projected = [
            {key: event.get(key) for key in keys}
            for event in events
        ]
        projected.sort(key=cls._stable)
        return cls._hash(
            {
                "contract_version": CONTRACT_VERSION,
                "campaign_id": str(campaign_id),
                "events": projected,
            }
        )

    @staticmethod
    def _audit_payload(row):
        payload = row.get("payload_json")
        if isinstance(payload, dict):
            return payload
        if isinstance(payload, str):
            try:
                return json.loads(payload)
            except Exception:
                return {}
        return {}

    def _completed_fingerprint(self, campaign_id, fingerprint):
        for row in self.metric_store.list_audit(campaign_id):
            if row.get("event_type") != "OPS007_FEEDBACK_LOOP_COMPLETED":
                continue
            payload = self._audit_payload(row)
            if payload.get("fingerprint") == fingerprint:
                return True
        return False

    @staticmethod
    def _metric_quality(events):
        values = {
            str(event.get("quality") or "").upper()
            for event in events
        }
        if "INVALID" in values:
            return "LOW"
        if "PARTIAL" in values:
            return "MEDIUM"
        return "HIGH"

    @staticmethod
    def _sample_size(metrics):
        candidates = []
        for key in (
            "views",
            "impressions",
            "reach",
            "engagements",
            "clicks",
            "leads",
        ):
            value = metrics.get(key)
            if value is None:
                continue
            try:
                candidates.append(float(value))
            except Exception:
                pass
        return int(max(candidates or [0]))

    def _content_payloads(self, *, campaign_id, events, objective):
        grouped = defaultdict(list)
        for event in events:
            content_ref = str(event.get("content_ref") or "").strip()
            if content_ref:
                grouped[content_ref].append(event)

        payloads = []
        for content_ref, rows in sorted(grouped.items()):
            metrics = {}
            for row in rows:
                metric_type = str(row.get("metric_type") or "")
                if not metric_type:
                    continue
                metrics[metric_type] = (
                    float(metrics.get(metric_type, 0))
                    + float(row.get("metric_value") or 0)
                )

            occurred = sorted(
                str(row.get("occurred_at") or "")
                for row in rows
                if row.get("occurred_at")
            )
            channels = sorted(
                {
                    str(row.get("channel") or "").upper()
                    for row in rows
                    if str(row.get("channel") or "").strip()
                }
            )
            evidence_refs = sorted(
                {
                    str(
                        row.get("source_ref")
                        or row.get("metric_event_id")
                        or ""
                    )
                    for row in rows
                    if row.get("source_ref") or row.get("metric_event_id")
                }
            )
            provider = channels[0] if len(channels) == 1 else "MULTI"

            payloads.append(
                {
                    "campaign_id": str(campaign_id),
                    "content_id": content_ref,
                    "content_version": None,
                    "provider": provider,
                    "objective": objective,
                    "metrics": metrics,
                    "sample_size": self._sample_size(metrics),
                    "observation_window": {
                        "start": occurred[0] if occurred else None,
                        "end": occurred[-1] if occurred else None,
                    },
                    "data_quality": self._metric_quality(rows),
                    "attribution_unknown_rate": 1.0,
                    "evidence_refs": evidence_refs,
                    "scope": {
                        "campaign_id": str(campaign_id),
                        "channel": provider,
                    },
                }
            )
        return payloads

    def _learning_handoff(self):
        if self.learning_service is None:
            return {
                "status": "NOT_CONFIGURED",
                "reason": "EXISTING_CONTENT_LEARNING_STORAGE_NOT_AVAILABLE",
                "publishing_authority": False,
                "optimization_authority": False,
            }
        return self.learning_service.handoff()

    @staticmethod
    def authority_summary():
        return {
            "publishing_authority": False,
            "optimization_proposal_authority": False,
            "optimization_execution_authority": False,
            "budget_mutation_authority": False,
            "provider_network_authority": False,
            "background_loop_authority": False,
        }

    def read(self, campaign_id):
        return {
            "contract_version": CONTRACT_VERSION,
            "campaign_id": str(campaign_id),
            "performance": (
                self.performance_service.get_campaign_performance(
                    campaign_id
                )
            ),
            "learning": self._learning_handoff(),
            "recommendations": (
                self.recommendation_service.get_campaign_recommendations(
                    campaign_id
                )
            ),
            "authority": self.authority_summary(),
        }

    def run(self, campaign_id):
        campaign_id = str(campaign_id)
        events = self.metric_store.list_metric_events(
            campaign_id=campaign_id
        )

        if not events:
            return {
                "result": "BLOCKED",
                "reason": "NO_METRIC_EVENTS",
                "contract_version": CONTRACT_VERSION,
                "campaign_id": campaign_id,
                "authority": self.authority_summary(),
            }

        fingerprint = self._fingerprint(campaign_id, events)
        source_types = self._source_types(events)

        if self._completed_fingerprint(campaign_id, fingerprint):
            return {
                "result": "DUPLICATE",
                "reason": "FEEDBACK_INPUT_UNCHANGED",
                "fingerprint": fingerprint,
                "source_type": self._primary_source_type(source_types),
                "source_types": source_types,
                "snapshot": self.read(campaign_id),
                "writes_performed": False,
                "authority": self.authority_summary(),
            }

        self.metric_store.append_audit(
            campaign_id,
            "OPS007_FEEDBACK_LOOP_STARTED",
            {
                "fingerprint": fingerprint,
                "contract_version": CONTRACT_VERSION,
                "source_types": source_types,
            },
        )

        try:
            intelligence = self.intelligence_service.reaggregate(
                campaign_id
            )
            performance = self.performance_service.analyze_campaign(
                campaign_id
            )
            snapshot = performance.get("snapshot") or {}
            objective = snapshot.get("goal_type") or ""

            content_results = []
            if self.learning_service is not None:
                payloads = self._content_payloads(
                    campaign_id=campaign_id,
                    events=events,
                    objective=objective,
                )
                for payload in payloads:
                    content_results.append(
                        self.learning_service.evaluate_content(payload)
                    )

            learning = self._learning_handoff()
            recommendations = (
                self.recommendation_service
                .analyze_campaign_recommendations(campaign_id)
            )

            result = {
                "result": "PASS",
                "contract_version": CONTRACT_VERSION,
                "campaign_id": campaign_id,
                "fingerprint": fingerprint,
                "source_type": self._primary_source_type(source_types),
                "source_types": source_types,
                "intelligence": intelligence,
                "performance": performance,
                "content_learning_evaluations": content_results,
                "learning": learning,
                "recommendations": recommendations,
                "optimization_proposal_created": False,
                "optimization_execution_triggered": False,
                "publishing_triggered": False,
                "budget_mutated": False,
                "provider_network_used": False,
                "authority": self.authority_summary(),
            }

            self.metric_store.append_audit(
                campaign_id,
                "OPS007_FEEDBACK_LOOP_COMPLETED",
                {
                    "fingerprint": fingerprint,
                    "contract_version": CONTRACT_VERSION,
                    "source_types": source_types,
                    "content_evaluations": len(content_results),
                    "recommendation_count": len(
                        recommendations.get("items") or []
                    ),
                },
            )
            return result

        except Exception as exc:
            self.metric_store.append_audit(
                campaign_id,
                "OPS007_FEEDBACK_LOOP_FAILED",
                {
                    "fingerprint": fingerprint,
                    "contract_version": CONTRACT_VERSION,
                    "error_code": type(exc).__name__,
                },
            )
            raise
