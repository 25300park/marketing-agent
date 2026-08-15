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

        attempt_count = int(
            item.get("attempt_count", 0)
            or 0
        )
        max_attempts = int(
            item.get("max_attempts", 0)
            or 0
        )
        if attempt_count >= max_attempts:
            return False, "ATTEMPT_BUDGET_EXHAUSTED"

        return True, ""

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

        return {
            "overview": overview,
            "queue": queue_rows,
            "receipts": receipts,
            "recoveries": recoveries,
        }
