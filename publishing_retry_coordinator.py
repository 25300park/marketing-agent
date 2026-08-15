# -*- coding: utf-8 -*-
"""Phase 3-J publishing retry coordinator.

NO_NETWORK / MOCK-ONLY.
Reuses Phase 2-J Queue policy, Phase 3-H execution, and Phase 3-I evidence.
"""

from __future__ import annotations

from publish_queue_service import PublishQueueService
from publisher_execution_engine import PublisherExecutionEngine
from delivery_receipt_service import DeliveryReceiptService
from publish_state_service import PublishStateService


class PublishingRetryCoordinator:
    def __init__(
        self,
        store,
        *,
        queue_service=None,
        execution_engine=None,
        receipt_service=None,
        state_service=None,
    ):
        self.store = store
        self.queue = (
            queue_service
            if queue_service is not None
            else PublishQueueService(store)
        )
        self.engine = (
            execution_engine
            if execution_engine is not None
            else PublisherExecutionEngine(
                store,
                queue_service=self.queue,
            )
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

    def _record_evidence(
        self,
        engine_result,
    ):
        if not isinstance(
            engine_result.get("execution"),
            dict,
        ):
            return {
                "receipt": None,
                "publish_state": None,
            }

        receipt = (
            self.receipts
            .record_from_engine_result(
                engine_result
            )
        )
        state = self.states.apply_receipt(
            receipt
        )
        return {
            "receipt": receipt,
            "publish_state": state,
        }

    def run_next_due(
        self,
        *,
        worker_id="10",
        now=None,
        lease_seconds=300,
        retry_delay_seconds=300,
        credential_ref="",
        credential_metadata=None,
        metadata=None,
    ):
        claimed = self.queue.claim_next(
            worker_id=worker_id,
            now=now,
            lease_seconds=lease_seconds,
            exclude_publish_states={
                "LIVE_CONFIRMED",
                "LIVE_FAILED",
                "UNKNOWN_DELIVERY",
            },
        )
        if claimed is None:
            return None

        engine_result = (
            self.engine.execute_claimed(
                claimed["queue_id"],
                claimed["claim_token"],
                credential_ref=credential_ref,
                credential_metadata=
                    credential_metadata,
                metadata=metadata,
                retry_delay_seconds=
                    retry_delay_seconds,
                now=now,
            )
        )

        try:
            evidence = self._record_evidence(
                engine_result
            )
        except ValueError as exc:
            # Execution already happened and Queue state is already owned by
            # Phase 3-H. Never re-execute merely because evidence persistence
            # failed.
            return {
                "ok": False,
                "queue": engine_result.get(
                    "queue"
                ),
                "engine_result":
                    engine_result,
                "receipt": None,
                "publish_state": None,
                "evidence_error":
                    str(exc),
                "recovery_required":
                    True,
                "network_used": False,
            }

        return {
            "ok": bool(
                engine_result.get("ok")
            ),
            "queue": engine_result.get(
                "queue"
            ),
            "engine_result":
                engine_result,
            "receipt":
                evidence["receipt"],
            "publish_state":
                evidence["publish_state"],
            "evidence_error": "",
            "recovery_required": False,
            "network_used": False,
        }
