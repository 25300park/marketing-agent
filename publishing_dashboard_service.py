# -*- coding: utf-8 -*-
"""Phase 3-K Publishing Dashboard read model.

NO_NETWORK / MOCK-ONLY.
Read-only aggregation of Queue, Delivery Receipt, Publish State, and
publishing recovery history.
"""

from __future__ import annotations

from delivery_receipt_service import DeliveryReceiptService
from publish_queue_service import PublishQueueService
from publish_state_service import PublishStateService
from publisher_job_service import PublisherJobService
from workflow_audit_recovery_service import (
    WorkflowAuditRecoveryService,
)


_QUEUE_STATUSES = (
    "SCHEDULED",
    "RETRY_WAIT",
    "CLAIMED",
    "DISPATCHED",
    "FAILED",
    "CANCELLED",
)

_DELIVERY_STATES = (
    "MOCK_CONFIRMED",
    "MOCK_FAILED",
    "LIVE_CONFIRMED",
    "LIVE_FAILED",
    "UNKNOWN_DELIVERY",
)


class PublishingDashboardService:
    def __init__(
        self,
        store,
        *,
        queue_service=None,
        receipt_service=None,
        state_service=None,
        publisher_service=None,
        recovery_service=None,
    ):
        self.store = store
        self.queue = (
            queue_service
            if queue_service is not None
            else PublishQueueService(store)
        )
        self.receipts = (
            receipt_service
            if receipt_service is not None
            else DeliveryReceiptService(store)
        )
        self.states = (
            state_service
            if state_service is not None
            else PublishStateService(store)
        )
        self.publisher = (
            publisher_service
            if publisher_service is not None
            else PublisherJobService(store)
        )
        self.recovery = (
            recovery_service
            if recovery_service is not None
            else WorkflowAuditRecoveryService(store)
        )

    @staticmethod
    def _bounded_limit(value, default=200):
        try:
            limit = int(
                default
                if value is None
                else value
            )
        except (TypeError, ValueError):
            raise ValueError(
                "PUBLISHING_DASHBOARD_LIMIT_INVALID"
            )
        if limit < 1:
            raise ValueError(
                "PUBLISHING_DASHBOARD_LIMIT_INVALID"
            )
        return min(limit, 1000)

    @staticmethod
    def _safe_receipt(row):
        return {
            "receipt_id": row.get("receipt_id", ""),
            "queue_id": row.get("queue_id", ""),
            "job_id": row.get("job_id", ""),
            "channel": row.get("channel", ""),
            "adapter_id": row.get("adapter_id", ""),
            "provider_reference": row.get(
                "provider_reference",
                "",
            ),
            "execution_mode": row.get("execution_mode", "NO_NETWORK"),
            "provider_request_id": row.get("provider_request_id", ""),
            "provider_http_status": row.get("provider_http_status"),
            "published_at": row.get("published_at", ""),
            "permalink": row.get("permalink", ""),
            "failure_class": row.get("failure_class", ""),
            "safe_error_code": row.get("safe_error_code", ""),
            "safe_error_message": row.get("safe_error_message", ""),
            "network_used": bool(row.get("network_used", False)),
            "execution_status": row.get(
                "execution_status",
                "",
            ),
            "delivery_status": row.get(
                "delivery_status",
                "",
            ),
            "error_code": row.get("error_code", ""),
            "retryable": bool(
                row.get("retryable", False)
            ),
            "executed_at": row.get("executed_at"),
            "recorded_at": row.get("recorded_at"),
        }

    @staticmethod
    def _safe_recovery(row):
        return {
            "recovery_id": row.get("recovery_id", ""),
            "entity_type": row.get("entity_type", ""),
            "entity_id": row.get("entity_id", ""),
            "action_type": row.get("action_type", ""),
            "status": row.get("status", ""),
            "reason": row.get("reason", ""),
            "actor": row.get("actor", ""),
            "created_at": row.get("created_at"),
            "completed_at": row.get("completed_at"),
        }

    @staticmethod
    def _recovery_projection(
        item,
        publish_state,
    ):
        if item.get("status") != "FAILED":
            return False, "QUEUE_NOT_FAILED"

        if publish_state == "MOCK_CONFIRMED":
            return False, "PUBLISH_STATE_MOCK_CONFIRMED"
        if publish_state == "LIVE_CONFIRMED":
            return False, "PUBLISH_STATE_LIVE_CONFIRMED"
        if publish_state == "UNKNOWN_DELIVERY":
            return False, "PUBLISH_STATE_UNKNOWN_DELIVERY"

        # Exhausted automatic retry budget is the normal terminal FAILED
        # condition. Phase 3-L.1 Manual Recovery explicitly grants one new
        # attempt, so budget exhaustion is not a display-level block.
        return True, ""


    def _credential_health_projection(
        self,
        item,
        safe_metadata,
        *,
        now=None,
    ):
        from production_health_service import (
            ProductionHealthService,
        )

        row = (
            dict(item)
            if isinstance(item, dict)
            else dict(item or {})
        )

        metadata = (
            dict(safe_metadata)
            if isinstance(safe_metadata, dict)
            else {}
        )

        forbidden = {
            "secret",
            "access_token",
            "refresh_token",
            "authorization",
            "client_secret",
            "raw_response",
        }

        safe_metadata_clean = {
            key: value
            for key, value in metadata.items()
            if str(key).strip().lower()
            not in forbidden
        }

        lifecycle = {
            "health_state": str(
                safe_metadata_clean.get(
                    "health_state"
                )
                or "UNKNOWN"
            ).strip().upper(),
            "warning_required": bool(
                safe_metadata_clean.get(
                    "warning_required"
                )
            ),
            "expires_at": (
                row.get("expires_at")
                or safe_metadata_clean.get(
                    "expires_at"
                )
                or ""
            ),
            "rotation_status": str(
                safe_metadata_clean.get(
                    "rotation_status"
                )
                or ""
            ).strip().upper(),
            "checked_at": (
                row.get("checked_at")
                or safe_metadata_clean.get(
                    "checked_at"
                )
                or ""
            ),
        }

        health_service = object.__new__(
            ProductionHealthService
        )

        snapshot = (
            health_service
            .build_credential_operational_snapshot(
                provider=(
                    row.get("channel")
                    or safe_metadata_clean.get(
                        "provider"
                    )
                    or ""
                ),
                credential_ref=(
                    row.get("credential_ref")
                    or ""
                ),
                lifecycle=lifecycle,
                now=now,
            )
        )

        alert = (
            health_service
            .build_credential_expiry_alert(
                snapshot
            )
        )

        return {
            "credential_ref": row.get(
                "credential_ref",
                "",
            ),
            "channel": row.get(
                "channel",
                "",
            ),
            "status": row.get(
                "status",
                "",
            ),
            "checked_at": row.get(
                "checked_at"
            ),
            "expires_at": row.get(
                "expires_at"
            ),
            "safe_metadata": safe_metadata_clean,
            "evidence_hash": row.get(
                "evidence_hash",
                "",
            ),
            "health_state": snapshot[
                "health_state"
            ],
            "freshness": snapshot[
                "freshness"
            ],
            "alert_state": alert[
                "alert_state"
            ],
            "severity": alert[
                "severity"
            ],
            "action_required": alert[
                "action_required"
            ],
            "safe_reason_code": alert[
                "code"
            ],
            "warning_required": snapshot[
                "warning_required"
            ],
            "remaining_seconds": snapshot[
                "remaining_seconds"
            ],
            "rotation_status": snapshot[
                "rotation_status"
            ],
        }


    def _credential_rotation_workflow_link(
        self,
        credential_row,
    ):
        item = (
            dict(credential_row)
            if isinstance(credential_row, dict)
            else {}
        )

        provider = str(
            item.get("provider")
            or item.get("channel")
            or ""
        ).strip().upper()

        credential_ref = str(
            item.get("credential_ref")
            or ""
        ).strip()

        health_state = str(
            item.get("health_state")
            or "UNKNOWN"
        ).strip().upper()

        freshness = str(
            item.get("freshness")
            or "UNKNOWN"
        ).strip().upper()

        alert_state = str(
            item.get("alert_state")
            or "NONE"
        ).strip().upper()

        action_required = str(
            item.get("action_required")
            or "NONE"
        ).strip().upper()

        safe_reason_code = str(
            item.get("safe_reason_code")
            or ""
        ).strip().upper()

        if freshness in {"STALE", "UNKNOWN"}:
            workflow_state = "INVESTIGATION_REQUIRED"
            rotation_allowed = False
            rotation_priority = "NONE"
        elif action_required == "ROTATION_REQUIRED":
            workflow_state = "ROTATION_REQUIRED"
            rotation_allowed = True
            rotation_priority = "HIGH"
        elif action_required == "ROTATION_RECOMMENDED":
            workflow_state = "ROTATION_RECOMMENDED"
            rotation_allowed = True
            rotation_priority = "NORMAL"
        elif action_required == "NONE":
            workflow_state = "NONE"
            rotation_allowed = False
            rotation_priority = "NONE"
        elif action_required == "INVESTIGATION_REQUIRED":
            workflow_state = "INVESTIGATION_REQUIRED"
            rotation_allowed = False
            rotation_priority = "NONE"
        else:
            workflow_state = "INVESTIGATION_REQUIRED"
            rotation_allowed = False
            rotation_priority = "NONE"

        return {
            "provider": provider,
            "credential_ref": credential_ref,
            "health_state": health_state,
            "alert_state": alert_state,
            "action_required": action_required,
            "rotation_workflow_state": workflow_state,
            "rotation_allowed": rotation_allowed,
            "rotation_priority": rotation_priority,
            "workflow_type": "MANUAL_ROTATION",
            "workflow_service": "credential_rotation_service",
            "safe_reason_code": safe_reason_code,
            "checked_at": item.get("checked_at"),
            "expires_at": item.get("expires_at"),
        }

    def build_dashboard(
        self,
        *,
        queue_limit=200,
        receipt_limit=200,
        recovery_limit=200,
    ):
        queue_limit = self._bounded_limit(
            queue_limit
        )
        receipt_limit = self._bounded_limit(
            receipt_limit
        )
        recovery_limit = self._bounded_limit(
            recovery_limit
        )

        overview = {
            status: 0
            for status in _QUEUE_STATUSES
        }
        overview.update({
            state: 0
            for state in _DELIVERY_STATES
        })

        queue_rows = []
        items = self.queue.list_items(
            limit=queue_limit
        )
        for item in items:
            status = str(
                item.get("status", "")
                or ""
            ).upper()
            if status in overview:
                overview[status] += 1

            job = self.publisher.get_job(
                item.get("job_id", "")
            )
            state = self.states.get_state(
                queue_id=item.get(
                    "queue_id",
                    "",
                )
            )
            publish_state = (
                state.get("current_state", "")
                if state
                else ""
            )
            if publish_state in _DELIVERY_STATES:
                overview[publish_state] += 1

            eligible, block_reason = (
                self._recovery_projection(
                    item,
                    publish_state,
                )
            )

            queue_rows.append({
                "queue_id": item.get(
                    "queue_id",
                    "",
                ),
                "job_id": item.get(
                    "job_id",
                    "",
                ),
                "channel": (
                    job.get("channel", "")
                    if job
                    else ""
                ),
                "status": status,
                "attempt_count": int(
                    item.get(
                        "attempt_count",
                        0,
                    )
                    or 0
                ),
                "max_attempts": int(
                    item.get(
                        "max_attempts",
                        0,
                    )
                    or 0
                ),
                "next_attempt_at": item.get(
                    "next_attempt_at"
                ),
                "last_error": item.get(
                    "last_error",
                    "",
                ),
                "publish_state":
                    publish_state,
                "recovery_eligible":
                    eligible,
                "recovery_block_reason":
                    block_reason,
            })

        receipts = [
            self._safe_receipt(row)
            for row in self.receipts.list_receipts(
                limit=receipt_limit
            )
        ]

        all_recoveries = (
            self.recovery.list_recoveries(
                limit=recovery_limit
            )
        )
        recoveries = [
            self._safe_recovery(row)
            for row in all_recoveries
            if (
                str(
                    row.get(
                        "entity_type",
                        "",
                    )
                ).upper()
                == "PUBLISH_QUEUE"
                and str(
                    row.get(
                        "action_type",
                        "",
                    )
                ).upper()
                in {
                    "PUBLISH_MANUAL_FAILED_RECOVERY",
                    "RETRY_FAILED_QUEUE",
                    "RECOVER_EXPIRED_CLAIM",
                }
            )
        ]

        import json
        with self.store._connect() as conn:
            provider_rows = conn.execute(
                "SELECT * FROM marketing_provider_activation ORDER BY channel"
            ).fetchall()
            health_rows = conn.execute(
                "SELECT * FROM marketing_credential_health ORDER BY channel, credential_ref"
            ).fetchall()
            confirm_rows = conn.execute(
                "SELECT * FROM marketing_live_publish_confirms ORDER BY created_at DESC, confirm_id DESC LIMIT 200"
            ).fetchall()
            reconciliation_rows = conn.execute(
                "SELECT * FROM marketing_publish_reconciliations ORDER BY resolved_at DESC, reconciliation_id DESC LIMIT 200"
            ).fetchall()

        providers = []
        for row in provider_rows:
            item = dict(row)
            try:
                targets = json.loads(item.pop("canary_targets_json", "[]") or "[]")
            except Exception:
                targets = []
            providers.append({
                "channel": item.get("channel", ""),
                "activation_state": item.get("activation_state", "DISABLED"),
                "canary_targets": targets,
                "promoted_by": item.get("promoted_by", ""),
                "promotion_note": item.get("promotion_note", ""),
                "updated_at": item.get("updated_at"),
            })

        credential_health = []
        for row in health_rows:
            item = dict(row)
            try:
                safe_metadata = json.loads(item.pop("safe_metadata_json", "{}") or "{}")
            except Exception:
                safe_metadata = {}
            projected = self._credential_health_projection(
                item,
                safe_metadata,
            )
            projected["rotation_workflow"] = (
                self._credential_rotation_workflow_link(
                    projected
                )
            )
            credential_health.append(
                projected
            )

        live_confirms = [{
            "confirm_id": row["confirm_id"],
            "queue_id": row["queue_id"],
            "job_id": row["job_id"],
            "attempt_ordinal": int(row["attempt_ordinal"]),
            "channel": row["channel"],
            "target_ref": row["target_ref"],
            "approved_by": row["approved_by"],
            "approved_at": row["approved_at"],
            "expires_at": row["expires_at"],
            "status": row["status"],
            "consumed_at": row["consumed_at"],
            "evidence_hash": row["evidence_hash"],
        } for row in confirm_rows]

        reconciliations = [dict(row) for row in reconciliation_rows]

        return {
            "overview": overview,
            "queue": queue_rows,
            "receipts": receipts,
            "recoveries": recoveries,
            "providers": providers,
            "credential_health": credential_health,
            "live_confirms": live_confirms,
            "reconciliations": reconciliations,
        }
