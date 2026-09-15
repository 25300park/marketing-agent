# -*- coding: utf-8 -*-
"""Phase 3-H Queue-driven Publisher Execution Engine.

NO_NETWORK / MOCK-ONLY.

`DISPATCHED` remains an internal publisher handoff/execution state.
External delivery state belongs to Phase 3-I and later.
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib

from publish_queue_service import PublishQueueService
from publisher_job_service import PublisherJobService
from publishing_execution_service import (
    PublishingExecutionService,
)
from src.foundations.publishing_contracts import EXECUTION_MODE_NO_NETWORK, EXECUTION_MODE_LIVE
from workflow_audit_recovery_service import WorkflowAuditRecoveryService


_AGENT10_IDS = frozenset({
    "10",
    "Agent 10",
})


class PublisherExecutionEngine:
    def __init__(
        self,
        store,
        *,
        queue_service=None,
        execution_service=None,
        live_preflight_service=None,
        live_confirm_service=None,
        audit_service=None,
    ):
        self.store = store
        self.queue = (
            queue_service
            if queue_service is not None
            else PublishQueueService(store)
        )
        self.publisher_jobs = (
            PublisherJobService(store)
        )
        self.execution = (
            execution_service
            if execution_service is not None
            else PublishingExecutionService(store)
        )
        self.live_preflight = live_preflight_service
        self.live_confirms = live_confirm_service
        self.audit = audit_service or WorkflowAuditRecoveryService(store)

    @staticmethod
    def _now_dt(value=None):
        if value is None:
            return datetime.now(
                timezone.utc
            )
        if isinstance(value, datetime):
            parsed = value
        else:
            parsed = datetime.fromisoformat(
                str(value).replace(
                    "Z",
                    "+00:00",
                )
            )
        if parsed.tzinfo is None:
            parsed = parsed.replace(
                tzinfo=timezone.utc
            )
        return parsed.astimezone(
            timezone.utc
        )

    def _active_claim(
        self,
        queue_id,
        claim_token,
        *,
        now=None,
    ):
        item = self.queue.get(
            queue_id
        )
        if item is None:
            raise ValueError(
                "PUBLISH_QUEUE_NOT_FOUND"
            )

        if item.get("status") != "CLAIMED":
            raise ValueError(
                "PUBLISH_QUEUE_NOT_CLAIMED"
            )

        token = str(
            claim_token or ""
        ).strip()
        current_token = str(
            item.get(
                "claim_token",
                "",
            )
            or ""
        ).strip()
        if (
            not token
            or token != current_token
        ):
            raise ValueError(
                "PUBLISH_QUEUE_CLAIM_TOKEN_INVALID"
            )

        claimed_by = str(
            item.get(
                "claimed_by",
                "",
            )
            or ""
        ).strip()
        if claimed_by not in _AGENT10_IDS:
            raise ValueError(
                "PUBLISH_QUEUE_AGENT10_REQUIRED"
            )

        expires_at = str(
            item.get(
                "claim_expires_at",
                "",
            )
            or ""
        ).strip()
        if expires_at:
            expires = datetime.fromisoformat(
                expires_at.replace(
                    "Z",
                    "+00:00",
                )
            )
            if expires.tzinfo is None:
                expires = expires.replace(
                    tzinfo=timezone.utc
                )
            if self._now_dt(now) >= (
                expires.astimezone(
                    timezone.utc
                )
            ):
                raise ValueError(
                    "PUBLISH_QUEUE_CLAIM_EXPIRED"
                )

        return item

    @staticmethod
    def _derive_execution_attempt_key(
        queue_item,
        execution,
    ):
        request = (
            execution.get("request", {})
            if isinstance(execution, dict)
            else {}
        )
        publishing_key = str(
            request.get("idempotency_key", "")
            or ""
        ).strip().lower()
        queue_id = str(
            queue_item.get("queue_id", "")
            or ""
        ).strip()
        attempt_count = int(
            queue_item.get("attempt_count", 0)
            or 0
        )
        if (
            not publishing_key
            or not queue_id
            or attempt_count < 1
        ):
            raise ValueError(
                "PUBLISH_EXECUTION_ATTEMPT_IDENTITY_INVALID"
            )
        raw = (
            publishing_key
            + "\n"
            + queue_id
            + "\n"
            + str(attempt_count)
        )
        return hashlib.sha256(
            raw.encode("utf-8")
        ).hexdigest()

    def _validate_publisher_job(
        self,
        queue_item,
    ):
        job_id = str(
            queue_item.get(
                "job_id",
                "",
            )
            or ""
        ).strip()
        if not job_id:
            raise ValueError(
                "PUBLISHER_JOB_NOT_FOUND"
            )

        job = self.publisher_jobs.get_job(
            job_id
        )
        if job is None:
            raise ValueError(
                "PUBLISHER_JOB_NOT_FOUND"
            )
        if job.get("status") != "PREVIEW_READY":
            raise ValueError(
                "PUBLISH_QUEUE_REQUIRES_PREVIEW_READY"
            )

        validation = (
            self.publisher_jobs
            .validate_job(job_id)
        )
        if not validation.get("valid"):
            raise ValueError(
                validation.get(
                    "reason",
                    "PUBLISHER_JOB_INVALID",
                )
            )
        return validation["job"]

    def _complete_failure(
        self,
        queue_item,
        claim_token,
        *,
        error_code,
        retryable=False,
        retry_delay_seconds=300,
        now=None,
        execution=None,
        execution_attempt_key="",
    ):
        safe_error = str(
            error_code
            or "ADAPTER_EXECUTION_FAILED"
        ).strip().upper()
        if not safe_error:
            safe_error = (
                "ADAPTER_EXECUTION_FAILED"
            )

        updated = self.queue.complete_claim(
            queue_item["queue_id"],
            claim_token,
            success=False,
            error=safe_error,
            retry_delay_seconds=
                retry_delay_seconds,
            now=now,
        )

        network_used = bool(
            isinstance(execution, dict)
            and isinstance(execution.get("result"), dict)
            and execution["result"].get("network_used") is True
        )
        result = {
            "ok": False,
            "queue": updated,
            "error_code": safe_error,
            "retryable":
                bool(retryable),
            "final_queue_status":
                updated["status"],
            "network_used": network_used,
        }
        if execution is not None:
            result["execution"] = execution
            result["execution_attempt_key"] = str(
                execution_attempt_key or ""
            ).strip().lower()
        return result

    def execute_claimed(
        self,
        queue_id,
        claim_token,
        credential_ref="",
        credential_metadata=None,
        metadata=None,
        retry_delay_seconds=300,
        now=None,
        execution_mode=EXECUTION_MODE_NO_NETWORK,
        live_confirm_id="",
    ):
        # Claim guard failures intentionally do not mutate Queue.
        item = self._active_claim(
            queue_id,
            claim_token,
            now=now,
        )

        try:
            job = (
                self._validate_publisher_job(
                    item
                )
            )

            mode = str(execution_mode or EXECUTION_MODE_NO_NETWORK).strip().upper()
            if mode == EXECUTION_MODE_LIVE:
                if self.live_preflight is None or self.live_confirms is None:
                    raise ValueError("LIVE_SAFETY_SERVICE_REQUIRED")
                self.live_preflight.validate(
                    queue_id=item["queue_id"],
                    attempt_ordinal=int(item.get("attempt_count", 0) or 0),
                    confirm_id=live_confirm_id,
                    credential_ref=credential_ref,
                    credential_metadata=credential_metadata,
                    now=now,
                )
                self.live_confirms.consume(live_confirm_id, now=now)
                self.audit.record_audit(entity_type="PUBLISH_QUEUE", entity_id=item["queue_id"], event_type="LIVE_CALL_STARTED", actor="Agent 10", snapshot={"job_id":job["job_id"],"attempt_ordinal":int(item.get("attempt_count",0) or 0),"confirm_id":str(live_confirm_id)})
            elif mode != EXECUTION_MODE_NO_NETWORK:
                raise ValueError("NETWORK_MODE_FORBIDDEN")

            execution = self.execution.execute(
                job["job_id"],
                metadata=metadata,
                credential_ref=
                    credential_ref,
                credential_metadata=
                    credential_metadata,
                execution_mode=mode,
            )
            execution_attempt_key = (
                self._derive_execution_attempt_key(
                    item,
                    execution,
                )
            )

            result = execution.get(
                "result",
                {},
            )
            expected_network = (mode == EXECUTION_MODE_LIVE)
            if result.get("network_used") is not expected_network:
                raise ValueError("NETWORK_MODE_FORBIDDEN")

            status = str(
                result.get(
                    "status",
                    "",
                )
                or ""
            ).strip().upper()

            if mode == EXECUTION_MODE_LIVE:
                self.audit.record_audit(
                    entity_type="PUBLISH_QUEUE",
                    entity_id=item["queue_id"],
                    event_type="LIVE_CALL_RESULT",
                    actor="Agent 10",
                    snapshot={
                        "job_id": job["job_id"],
                        "attempt_ordinal": int(item.get("attempt_count", 0) or 0),
                        "adapter_id": str(result.get("adapter_id", "") or ""),
                        "status": status,
                        "failure_class": str(result.get("failure_class", "") or ""),
                        "provider_reference": str(result.get("provider_reference", "") or ""),
                        "network_used": bool(result.get("network_used", False)),
                        "safe_error_code": str(result.get("safe_error_code", "") or result.get("error_code", "") or ""),
                    },
                )

            if status != "SUCCESS":
                return self._complete_failure(
                    item,
                    claim_token,
                    error_code=(
                        result.get("error_code")
                        or result.get("failure_class")
                        or "ADAPTER_EXECUTION_FAILED"
                    ),
                    retryable=bool(
                        result.get(
                            "retryable",
                            False,
                        )
                    ),
                    retry_delay_seconds=
                        retry_delay_seconds,
                    now=now,
                    execution=execution,
                    execution_attempt_key=
                        execution_attempt_key,
                )

            updated = (
                self.queue.complete_claim(
                    item["queue_id"],
                    claim_token,
                    success=True,
                    now=now,
                )
            )
            if (
                updated.get("status")
                != "DISPATCHED"
            ):
                raise ValueError(
                    "PUBLISH_QUEUE_DISPATCH_FAILED"
                )

            return {
                "ok": True,
                "queue": updated,
                "execution": execution,
                "execution_attempt_key":
                    execution_attempt_key,
                "final_queue_status":
                    "DISPATCHED",
                "network_used": bool(result.get("network_used", False)),
            }

        except ValueError as exc:
            # A valid active Agent 10 claim reached downstream validation.
            # Complete it through the existing Queue failure path so it
            # cannot remain stranded in CLAIMED.
            current = self.queue.get(
                item["queue_id"]
            )
            if (
                current is not None
                and current.get("status")
                    == "CLAIMED"
                and str(
                    current.get(
                        "claim_token",
                        "",
                    )
                    or ""
                ).strip()
                    == str(
                        claim_token
                        or ""
                    ).strip()
                and str(
                    current.get(
                        "claimed_by",
                        "",
                    )
                    or ""
                ).strip()
                    in _AGENT10_IDS
            ):
                return self._complete_failure(
                    current,
                    claim_token,
                    error_code=str(exc),
                    retryable=False,
                    retry_delay_seconds=
                        retry_delay_seconds,
                    now=now,
                )
            raise
