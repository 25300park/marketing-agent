from __future__ import annotations

from facebook_graph_transport import (
    FacebookGraphTransport,
    FacebookTransportError,
)
from publisher_adapter import PublisherAdapter
from src.foundations.facebook_adapter_contracts import validate_facebook_request
from src.foundations.publishing_contracts import (
    EXECUTION_MODE_LIVE,
    utc_now,
)


class FacebookRealPublisherAdapter(PublisherAdapter):
    adapter_id = "LIVE_FACEBOOK"
    channel = "FACEBOOK"
    execution_mode = EXECUTION_MODE_LIVE

    def __init__(
        self,
        *,
        transport: FacebookGraphTransport,
        credential_resolver,
        timeout_seconds: float = 10.0,
    ):
        self.transport = transport
        self.credential_resolver = credential_resolver
        self.timeout_seconds = float(timeout_seconds)

    def capabilities(self):
        return {
            "adapter_id": self.adapter_id,
            "channel": self.channel,
            "execution_mode": self.execution_mode,
            "mock_only": False,
            "network_allowed": True,
            "published": True,
            "resource": "/{page-id}/feed",
            "method": "POST",
            "supports_idempotency": True,
            "resolves_credentials": True,
            "uploads_media": False,
        }

    def execute(self, request):
        raise ValueError("NETWORK_MODE_FORBIDDEN")

    @staticmethod
    def _safe_failure_result(
        *,
        item,
        error_code: str,
        retryable: bool,
        message: str,
    ):
        return {
            "request_id": item["request_id"],
            "adapter_id": FacebookRealPublisherAdapter.adapter_id,
            "channel": FacebookRealPublisherAdapter.channel,
            "status": "FAILED",
            "execution_mode": EXECUTION_MODE_LIVE,
            "idempotency_key": item["idempotency_key"],
            "provider_reference": "",
            "message": str(message or "FACEBOOK_PROVIDER_ERROR"),
            "error_code": str(error_code or "PROVIDER_ERROR").strip().upper(),
            "retryable": bool(retryable),
            "executed_at": utc_now(),
            "network_used": True,
        }

    @staticmethod
    def _canonical_error_code(category: str) -> str:
        category = str(category or "").strip().upper()
        if category == "RATE_LIMIT":
            return "RATE_LIMIT"
        if category == "NETWORK_TIMEOUT":
            return "TIMEOUT"
        if category in {"AUTH_ERROR", "INSUFFICIENT_SCOPE"}:
            return "AUTHORIZATION_INVALID"
        return "PROVIDER_ERROR"


    def health_check(
        self,
        credential_ref,
        credential_metadata,
    ):
        credential_ref = str(
            credential_ref or ""
        ).strip()

        checked_at = utc_now()

        if not credential_ref:
            return {
                "healthy": False,
                "channel": self.channel,
                "credential_ref": "",
                "secret_resolved": False,
                "credential_type": "",
                "scopes": [],
                "scope_status": "",
                "expires_at": "",
                "expiry_source": "",
                "rotation_status": "",
                "provider_identity_verified": False,
                "target_binding_verified": False,
                "checked_at": checked_at,
                "network_used": False,
                "safe_error_code": (
                    "CREDENTIAL_REFERENCE_REQUIRED"
                ),
            }

        if not isinstance(
            credential_metadata,
            dict,
        ):
            return {
                "healthy": False,
                "channel": self.channel,
                "credential_ref": credential_ref,
                "secret_resolved": False,
                "credential_type": "",
                "scopes": [],
                "scope_status": "",
                "expires_at": "",
                "expiry_source": "",
                "rotation_status": "",
                "provider_identity_verified": False,
                "target_binding_verified": False,
                "checked_at": checked_at,
                "network_used": False,
                "safe_error_code": (
                    "CREDENTIAL_METADATA_INVALID"
                ),
            }

        metadata = dict(
            credential_metadata
        )

        def safe_result(
            *,
            healthy,
            secret_resolved,
            safe_error_code="",
        ):
            scopes = metadata.get(
                "scopes"
            )
            if not isinstance(
                scopes,
                (list, tuple),
            ):
                scopes = []

            return {
                "healthy": bool(healthy),
                "channel": self.channel,
                "credential_ref": credential_ref,
                "secret_resolved": bool(
                    secret_resolved
                ),
                "credential_type": str(
                    metadata.get(
                        "credential_type"
                    )
                    or ""
                ),
                "scopes": [
                    str(item)
                    for item in scopes
                ],
                "scope_status": str(
                    metadata.get(
                        "scope_status"
                    )
                    or ""
                ),
                "expires_at": str(
                    metadata.get(
                        "expires_at"
                    )
                    or ""
                ),
                "expiry_source": str(
                    metadata.get(
                        "expiry_source"
                    )
                    or ""
                ),
                "rotation_status": str(
                    metadata.get(
                        "rotation_status"
                    )
                    or ""
                ),
                "provider_identity_verified": bool(
                    metadata.get(
                        "provider_identity_verified"
                    )
                ),
                "target_binding_verified": bool(
                    metadata.get(
                        "target_binding_verified"
                    )
                ),
                "checked_at": checked_at,
                "network_used": False,
                "safe_error_code": str(
                    safe_error_code or ""
                ),
            }

        try:
            resolved = (
                self.credential_resolver.resolve(
                    "FACEBOOK",
                    credential_ref,
                    metadata,
                )
            )
        except ValueError as exc:
            code = str(exc or "").strip()
            return safe_result(
                healthy=False,
                secret_resolved=False,
                safe_error_code=(
                    code
                    or
                    "CREDENTIAL_RESOLUTION_FAILED"
                ),
            )

        if not isinstance(
            resolved,
            dict,
        ):
            return safe_result(
                healthy=False,
                secret_resolved=False,
                safe_error_code=(
                    "CREDENTIAL_RESOLUTION_FAILED"
                ),
            )

        credential = str(
            resolved.get("secret")
            or ""
        ).strip()

        if not credential:
            return safe_result(
                healthy=False,
                secret_resolved=False,
                safe_error_code=(
                    "CREDENTIAL_RESOLUTION_FAILED"
                ),
            )

        return safe_result(
            healthy=True,
            secret_resolved=True,
        )

    def execute_live(
        self,
        request,
        *,
        credential_ref="",
        credential_metadata=None,
    ):
        item = validate_facebook_request(request)

        if item["execution_mode"] != EXECUTION_MODE_LIVE:
            raise ValueError("NETWORK_MODE_FORBIDDEN")

        credential_ref = str(credential_ref or "").strip()
        if not credential_ref:
            raise ValueError("CREDENTIAL_REFERENCE_REQUIRED")

        page_id = str(item.get("target_ref") or "").strip()
        if not page_id:
            raise ValueError("FACEBOOK_PAGE_ID_REQUIRED")

        preview = item["preview_payload"]
        preview_target = str(preview.get("target_ref") or "").strip()
        if preview_target != page_id:
            raise ValueError("FACEBOOK_TARGET_DRIFT")

        provider_payload = dict(preview["body"])
        provider_payload.pop("published", None)

        resolved = self.credential_resolver.resolve(
            "FACEBOOK",
            credential_ref,
            credential_metadata or {},
        )
        if not isinstance(resolved, dict):
            raise ValueError("CREDENTIAL_RESOLUTION_FAILED")

        credential = str(resolved.get("secret") or "").strip()
        if not credential:
            raise ValueError("CREDENTIAL_RESOLUTION_FAILED")

        try:
            transport_result = self.transport.publish_page_post(
                credential=credential,
                page_id=page_id,
                prepared_payload=provider_payload,
                idempotency_key=item["idempotency_key"],
                timeout_seconds=self.timeout_seconds,
            )
        except FacebookTransportError as exc:
            return self._safe_failure_result(
                item=item,
                error_code=self._canonical_error_code(exc.category),
                retryable=exc.retryable,
                message=f"FACEBOOK_{str(exc.category or 'PROVIDER_ERROR').strip().upper()}",
            )

        if (
            transport_result.provider != "FACEBOOK"
            or not transport_result.provider_post_id
            or transport_result.network_used is not True
            or transport_result.idempotency_key != item["idempotency_key"]
        ):
            return self._safe_failure_result(
                item=item,
                error_code="ADAPTER_EXECUTION_FAILED",
                retryable=False,
                message="FACEBOOK_TRANSPORT_RESULT_INVALID",
            )

        return {
            "request_id": item["request_id"],
            "adapter_id": self.adapter_id,
            "channel": self.channel,
            "status": "SUCCESS",
            "execution_mode": EXECUTION_MODE_LIVE,
            "idempotency_key": item["idempotency_key"],
            "provider_reference": (
                "facebook://" + str(transport_result.provider_post_id)
            ),
            "message": "FACEBOOK_PAGE_POST_CONFIRMED",
            "error_code": "",
            "retryable": False,
            "executed_at": utc_now(),
            "network_used": True,
        }
