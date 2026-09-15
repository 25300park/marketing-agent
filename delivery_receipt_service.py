# -*- coding: utf-8 -*-
"""Phase 3-I immutable mock delivery receipt service.

NO_NETWORK / MOCK-ONLY.
"""

from __future__ import annotations

import hashlib
import json
import re
import uuid

from src.foundations.publishing_contracts import (
    PUBLISH_RESULT_STATUSES,
    SUPPORTED_CHANNELS,
    canonical_json,
)


_ALLOWED_DELIVERY_STATUSES = frozenset({
    "MOCK_CONFIRMED",
    "MOCK_FAILED",
    "LIVE_CONFIRMED",
    "LIVE_FAILED",
    "UNKNOWN_DELIVERY",
})

_SECRET_KEYS = frozenset({
    "authorization",
    "authorization_header",
    "access_token",
    "refresh_token",
    "bot_token",
    "app_password",
    "private_key",
    "client_secret",
    "api_key",
    "password",
    "secret",
})

_RAW_PROVIDER_KEYS = frozenset({
    "raw_response",
    "response_body",
    "raw_body",
    "headers",
    "response_headers",
    "authorization",
    "cookie",
})

_SECRET_VALUE_PATTERNS = (
    re.compile(r"(?i)bearer\\s+[a-z0-9._~+/=-]{6,}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
)


class DeliveryReceiptService:
    def __init__(self, store):
        self.store = store

    @staticmethod
    def _required_text(value, code):
        text = str(value or "").strip()
        if not text:
            raise ValueError(code)
        return text

    @staticmethod
    def _normalize_channel(value):
        channel = str(value or "").strip().upper()
        if channel not in SUPPORTED_CHANNELS:
            raise ValueError(
                "DELIVERY_RECEIPT_CHANNEL_INVALID"
            )
        return channel

    @staticmethod
    def _row(row):
        if row is None:
            return None
        item = dict(row)
        item["network_used"] = bool(
            item.get("network_used", 0)
        )
        item["retryable"] = bool(
            item.get("retryable", 0)
        )
        return item

    @classmethod
    def _assert_secret_free(cls, value):
        def walk(node):
            if isinstance(node, dict):
                for key, child in node.items():
                    normalized_key = str(
                        key or ""
                    ).strip().lower()
                    if normalized_key in _SECRET_KEYS:
                        if str(
                            child or ""
                        ).strip():
                            raise ValueError(
                                "DELIVERY_RECEIPT_SECRET_MATERIAL_FORBIDDEN"
                            )
                    if normalized_key in _RAW_PROVIDER_KEYS:
                        raise ValueError(
                            "DELIVERY_RECEIPT_RAW_EVIDENCE_FORBIDDEN"
                        )
                    walk(child)
                return
            if isinstance(node, (list, tuple)):
                for child in node:
                    walk(child)
                return
            if isinstance(node, str):
                for pattern in _SECRET_VALUE_PATTERNS:
                    if pattern.search(node):
                        raise ValueError(
                            "DELIVERY_RECEIPT_SECRET_MATERIAL_FORBIDDEN"
                        )

        walk(value)

    @staticmethod
    def _delivery_status(status, execution_mode, failure_class="", provider_reference=""):
        mode = str(execution_mode or "").strip().upper()
        failure = str(failure_class or "").strip().upper()
        if mode == "NO_NETWORK":
            if status == "SUCCESS":
                return "MOCK_CONFIRMED"
            if status in {"FAILED", "BLOCKED"}:
                return "MOCK_FAILED"
        elif mode == "LIVE":
            if status == "SUCCESS":
                if not str(provider_reference or "").strip():
                    raise ValueError("DELIVERY_RECEIPT_PROVIDER_REFERENCE_REQUIRED")
                return "LIVE_CONFIRMED"
            if status in {"FAILED", "BLOCKED"}:
                if failure == "AMBIGUOUS_NETWORK":
                    return "UNKNOWN_DELIVERY"
                return "LIVE_FAILED"
        raise ValueError(
            "DELIVERY_RECEIPT_EXECUTION_STATUS_INVALID"
        )

    def _normalize_engine_result(
        self,
        engine_result,
    ):
        if not isinstance(engine_result, dict):
            raise ValueError(
                "DELIVERY_RECEIPT_ENGINE_RESULT_INVALID"
            )

        self._assert_secret_free(engine_result)

        queue = engine_result.get("queue")
        execution = engine_result.get("execution")
        if not isinstance(queue, dict):
            raise ValueError(
                "DELIVERY_RECEIPT_QUEUE_REQUIRED"
            )
        if not isinstance(execution, dict):
            raise ValueError(
                "DELIVERY_RECEIPT_EXECUTION_REQUIRED"
            )

        request = execution.get("request")
        adapter = execution.get("adapter")
        result = execution.get("result")
        if not isinstance(request, dict):
            raise ValueError(
                "DELIVERY_RECEIPT_REQUEST_REQUIRED"
            )
        if not isinstance(adapter, dict):
            raise ValueError(
                "DELIVERY_RECEIPT_ADAPTER_REQUIRED"
            )
        if not isinstance(result, dict):
            raise ValueError(
                "DELIVERY_RECEIPT_RESULT_REQUIRED"
            )

        queue_id = self._required_text(
            queue.get("queue_id"),
            "DELIVERY_RECEIPT_QUEUE_ID_REQUIRED",
        )

        with self.store._connect() as conn:
            stored_queue_row = conn.execute(
                """
                SELECT *
                FROM marketing_publish_queue
                WHERE queue_id = ?
                LIMIT 1
                """,
                (queue_id,),
            ).fetchone()
        if stored_queue_row is None:
            raise ValueError(
                "DELIVERY_RECEIPT_QUEUE_NOT_FOUND"
            )
        stored_queue = dict(
            stored_queue_row
        )

        queue_job_id = self._required_text(
            queue.get("job_id"),
            "DELIVERY_RECEIPT_JOB_ID_REQUIRED",
        )
        request_job_id = self._required_text(
            request.get("job_id"),
            "DELIVERY_RECEIPT_JOB_ID_REQUIRED",
        )
        if queue_job_id != request_job_id:
            raise ValueError(
                "DELIVERY_RECEIPT_JOB_ID_MISMATCH"
            )
        if str(
            stored_queue.get(
                "job_id",
                "",
            )
        ).strip() != queue_job_id:
            raise ValueError(
                "DELIVERY_RECEIPT_JOB_ID_MISMATCH"
            )
        job_id = queue_job_id

        request_id = self._required_text(
            request.get("request_id"),
            "DELIVERY_RECEIPT_REQUEST_ID_REQUIRED",
        )
        result_request_id = self._required_text(
            result.get("request_id"),
            "DELIVERY_RECEIPT_REQUEST_ID_REQUIRED",
        )
        if request_id != result_request_id:
            raise ValueError(
                "DELIVERY_RECEIPT_REQUEST_ID_MISMATCH"
            )

        request_channel = self._normalize_channel(
            request.get("channel")
        )
        adapter_channel = self._normalize_channel(
            adapter.get("channel")
        )
        result_channel = self._normalize_channel(
            result.get("channel")
        )
        if not (
            request_channel
            == adapter_channel
            == result_channel
        ):
            raise ValueError(
                "DELIVERY_RECEIPT_CHANNEL_MISMATCH"
            )
        channel = request_channel

        adapter_id = self._required_text(
            result.get("adapter_id")
            or adapter.get("adapter_id"),
            "DELIVERY_RECEIPT_ADAPTER_ID_REQUIRED",
        )
        declared_adapter_id = self._required_text(
            adapter.get("adapter_id"),
            "DELIVERY_RECEIPT_ADAPTER_ID_REQUIRED",
        )
        if adapter_id != declared_adapter_id:
            raise ValueError(
                "DELIVERY_RECEIPT_ADAPTER_ID_MISMATCH"
            )

        request_key = self._required_text(
            request.get("idempotency_key"),
            "DELIVERY_RECEIPT_IDEMPOTENCY_KEY_REQUIRED",
        )
        result_key = self._required_text(
            result.get("idempotency_key"),
            "DELIVERY_RECEIPT_IDEMPOTENCY_KEY_REQUIRED",
        )
        if request_key != result_key:
            raise ValueError(
                "DELIVERY_RECEIPT_IDEMPOTENCY_MISMATCH"
            )
        if not re.fullmatch(
            r"[0-9a-fA-F]{64}",
            request_key,
        ):
            raise ValueError(
                "DELIVERY_RECEIPT_IDEMPOTENCY_KEY_INVALID"
            )
        idempotency_key = request_key.lower()

        execution_attempt_key = self._required_text(
            engine_result.get("execution_attempt_key"),
            "DELIVERY_RECEIPT_EXECUTION_ATTEMPT_KEY_REQUIRED",
        ).lower()
        if not re.fullmatch(
            r"[0-9a-f]{64}",
            execution_attempt_key,
        ):
            raise ValueError(
                "DELIVERY_RECEIPT_EXECUTION_ATTEMPT_KEY_INVALID"
            )

        provider_reference = str(
            result.get("provider_reference", "") or ""
        ).strip()

        status = str(
            result.get("status", "")
        ).strip().upper()
        if status not in PUBLISH_RESULT_STATUSES:
            raise ValueError(
                "DELIVERY_RECEIPT_EXECUTION_STATUS_INVALID"
            )

        request_mode = str(request.get("execution_mode", "")).strip().upper()
        adapter_mode = str(adapter.get("execution_mode", "")).strip().upper()
        result_mode = str(result.get("execution_mode", "")).strip().upper()
        if not request_mode or not (request_mode == adapter_mode == result_mode):
            raise ValueError("DELIVERY_RECEIPT_EXECUTION_MODE_MISMATCH")
        if request_mode not in {"NO_NETWORK", "LIVE"}:
            raise ValueError("DELIVERY_RECEIPT_EXECUTION_MODE_INVALID")
        expected_network = (request_mode == "LIVE")
        if result.get("network_used") is not expected_network or engine_result.get("network_used") is not expected_network:
            if request_mode == "NO_NETWORK":
                raise ValueError("DELIVERY_RECEIPT_NETWORK_FORBIDDEN")
            raise ValueError("DELIVERY_RECEIPT_NETWORK_EVIDENCE_INVALID")
        execution_mode = request_mode
        network_used = expected_network
        if execution_mode == "NO_NETWORK" and not provider_reference:
            raise ValueError("DELIVERY_RECEIPT_PROVIDER_REFERENCE_REQUIRED")

        queue_status = str(
            queue.get("status", "")
        ).strip().upper()
        final_queue_status = str(
            engine_result.get(
                "final_queue_status",
                "",
            )
        ).strip().upper()
        if queue_status != final_queue_status:
            raise ValueError(
                "DELIVERY_RECEIPT_QUEUE_STATUS_MISMATCH"
            )
        if str(
            stored_queue.get(
                "status",
                "",
            )
        ).strip().upper() != queue_status:
            raise ValueError(
                "DELIVERY_RECEIPT_QUEUE_STATUS_MISMATCH"
            )

        ok = engine_result.get("ok")
        if status == "SUCCESS":
            if (
                ok is not True
                or queue_status != "DISPATCHED"
            ):
                raise ValueError(
                    "DELIVERY_RECEIPT_SUCCESS_STATE_INVALID"
                )
        else:
            if (
                ok is not False
                or queue_status
                    not in {
                        "RETRY_WAIT",
                        "FAILED",
                    }
            ):
                raise ValueError(
                    "DELIVERY_RECEIPT_FAILURE_STATE_INVALID"
                )

        error_code = str(
            result.get("error_code", "")
        ).strip().upper()
        retryable = bool(
            result.get("retryable", False)
        )
        executed_at = self._required_text(
            result.get("executed_at"),
            "DELIVERY_RECEIPT_EXECUTED_AT_REQUIRED",
        )
        failure_class = str(result.get("failure_class", "") or "").strip().upper()
        if failure_class and failure_class not in {"AUTH_FAILURE", "RATE_LIMITED", "PROVIDER_REJECTED", "PROVIDER_FAILURE", "AMBIGUOUS_NETWORK"}:
            raise ValueError("DELIVERY_RECEIPT_FAILURE_CLASS_INVALID")
        provider_request_id = str(result.get("provider_request_id", "") or "").strip()
        provider_http_status = result.get("provider_http_status")
        if provider_http_status not in (None, ""):
            try:
                provider_http_status = int(provider_http_status)
            except Exception as exc:
                raise ValueError("DELIVERY_RECEIPT_PROVIDER_HTTP_STATUS_INVALID") from exc
        else:
            provider_http_status = None
        published_at = str(result.get("published_at", "") or "").strip()
        permalink = str(result.get("permalink", "") or "").strip()
        safe_error_code = str(result.get("safe_error_code", error_code) or "").strip().upper()
        safe_error_message = str(result.get("safe_error_message", result.get("message", "")) or "").strip()
        delivery_status = self._delivery_status(
            status, execution_mode, failure_class, provider_reference
        )

        canonical = {
            "queue_id": queue_id,
            "job_id": job_id,
            "request_id": request_id,
            "channel": channel,
            "adapter_id": adapter_id,
            "idempotency_key": idempotency_key,
            "execution_attempt_key":
                execution_attempt_key,
            "provider_reference":
                provider_reference,
            "execution_mode": execution_mode,
            "provider_request_id": provider_request_id,
            "provider_http_status": provider_http_status,
            "published_at": published_at,
            "permalink": permalink,
            "failure_class": failure_class,
            "safe_error_code": safe_error_code,
            "safe_error_message": safe_error_message,
            "execution_status": status,
            "delivery_status":
                delivery_status,
            "network_used": network_used,
            "error_code": error_code,
            "retryable": retryable,
            "executed_at": executed_at,
        }
        receipt_hash = hashlib.sha256(
            canonical_json(
                canonical
            ).encode("utf-8")
        ).hexdigest()

        return {
            **canonical,
            "receipt_hash": receipt_hash,
        }

    def record_from_engine_result(
        self,
        engine_result,
    ):
        normalized = (
            self._normalize_engine_result(
                engine_result
            )
        )

        existing = (
            self.get_by_execution_attempt_key(
                normalized[
                    "execution_attempt_key"
                ]
            )
        )
        if existing is not None:
            if (
                existing["receipt_hash"]
                == normalized[
                    "receipt_hash"
                ]
            ):
                return existing
            raise ValueError(
                "DELIVERY_RECEIPT_ATTEMPT_IDEMPOTENCY_CONFLICT"
            )

        receipt_id = (
            "RECEIPT-"
            + normalized[
                "receipt_hash"
            ][:24]
        )
        recorded_at = self.store._now()

        with self.store._connect() as conn:
            try:
                conn.execute(
                    """
                    INSERT INTO marketing_delivery_receipts (
                        receipt_id,
                        queue_id,
                        job_id,
                        request_id,
                        channel,
                        adapter_id,
                        idempotency_key,
                        execution_attempt_key,
                        provider_reference,
                        execution_mode,
                        provider_request_id,
                        provider_http_status,
                        published_at,
                        permalink,
                        failure_class,
                        safe_error_code,
                        safe_error_message,
                        execution_status,
                        delivery_status,
                        network_used,
                        error_code,
                        retryable,
                        executed_at,
                        recorded_at,
                        receipt_hash
                    ) VALUES (
                        ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                        ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
                        ?, ?, ?, ?, ?
                    )
                    """,
                    (
                        receipt_id,
                        normalized["queue_id"],
                        normalized["job_id"],
                        normalized["request_id"],
                        normalized["channel"],
                        normalized["adapter_id"],
                        normalized["idempotency_key"],
                        normalized["execution_attempt_key"],
                        normalized["provider_reference"],
                        normalized["execution_mode"],
                        normalized["provider_request_id"],
                        normalized["provider_http_status"],
                        normalized["published_at"],
                        normalized["permalink"],
                        normalized["failure_class"],
                        normalized["safe_error_code"],
                        normalized["safe_error_message"],
                        normalized["execution_status"],
                        normalized["delivery_status"],
                        1 if normalized["network_used"] else 0,
                        normalized["error_code"],
                        1 if normalized["retryable"] else 0,
                        normalized["executed_at"],
                        recorded_at,
                        normalized["receipt_hash"],
                    ),
                )
                conn.commit()
            except Exception:
                # Re-check unique attempt identity under a race.
                concurrent = self.get_by_execution_attempt_key(
                    normalized["execution_attempt_key"]
                )
                if (
                    concurrent is not None
                    and concurrent["receipt_hash"]
                        == normalized["receipt_hash"]
                ):
                    return concurrent
                raise

        return self.get_receipt(
            receipt_id
        )

    def get_receipt(self, receipt_id):
        with self.store._connect() as conn:
            row = conn.execute(
                """
                SELECT *
                FROM marketing_delivery_receipts
                WHERE receipt_id = ?
                LIMIT 1
                """,
                (str(receipt_id),),
            ).fetchone()
        return self._row(row)

    def get_by_execution_attempt_key(
        self,
        execution_attempt_key,
    ):
        with self.store._connect() as conn:
            row = conn.execute(
                """
                SELECT *
                FROM marketing_delivery_receipts
                WHERE execution_attempt_key = ?
                LIMIT 1
                """,
                (
                    str(
                        execution_attempt_key
                    ).strip(),
                ),
            ).fetchone()
        return self._row(row)

    def get_by_idempotency_key(
        self,
        idempotency_key,
    ):
        with self.store._connect() as conn:
            row = conn.execute(
                """
                SELECT *
                FROM marketing_delivery_receipts
                WHERE idempotency_key = ?
                ORDER BY recorded_at DESC,
                         rowid DESC
                LIMIT 1
                """,
                (
                    str(
                        idempotency_key
                    ).strip().lower(),
                ),
            ).fetchone()
        return self._row(row)

    def list_receipts(
        self,
        queue_id=None,
        job_id=None,
        channel=None,
        limit=100,
    ):
        clauses = []
        params = []

        if queue_id is not None:
            clauses.append(
                "queue_id = ?"
            )
            params.append(
                str(queue_id)
            )
        if job_id is not None:
            clauses.append(
                "job_id = ?"
            )
            params.append(
                str(job_id)
            )
        if channel is not None:
            clauses.append(
                "channel = ?"
            )
            params.append(
                self._normalize_channel(
                    channel
                )
            )

        where_sql = (
            "WHERE "
            + " AND ".join(clauses)
            if clauses
            else ""
        )

        with self.store._connect() as conn:
            rows = conn.execute(
                f"""
                SELECT *
                FROM marketing_delivery_receipts
                {where_sql}
                ORDER BY recorded_at ASC,
                         receipt_id ASC
                LIMIT ?
                """,
                (
                    *params,
                    max(
                        1,
                        min(
                            int(limit),
                            1000,
                        ),
                    ),
                ),
            ).fetchall()

        return [
            self._row(row)
            for row in rows
        ]
