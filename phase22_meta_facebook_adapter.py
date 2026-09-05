from phase22_credential_boundary import redact_sensitive
from phase22_provider_base import normalize_transport_error


class MetaFacebookAdapter:
    PROVIDER = "META"
    CHANNEL = "FACEBOOK"

    def __init__(self, transport, config: dict):
        self.transport = transport
        self.config = dict(config or {})

    def validate_provider_capability(self, request: dict) -> dict:
        if request.get("provider") != self.PROVIDER:
            return {"allowed": False, "reason": "FACEBOOK_PROVIDER_MISMATCH"}
        if request.get("channel") != self.CHANNEL:
            return {"allowed": False, "reason": "FACEBOOK_CHANNEL_MISMATCH"}
        if request.get("mode") != "CANARY":
            return {"allowed": False, "reason": "FACEBOOK_CANARY_MODE_REQUIRED"}
        if request.get("operation") != "PUBLISH":
            return {"allowed": False, "reason": "FACEBOOK_OPERATION_NOT_ALLOWED"}
        if not request.get("credential_ref"):
            return {"allowed": False, "reason": "FACEBOOK_CREDENTIAL_REF_REQUIRED"}
        return {"allowed": True, "reason": "FACEBOOK_PROVIDER_CAPABILITY_ALLOWED"}

    def prepare_delivery(self, request: dict) -> dict:
        capability = self.validate_provider_capability(request)
        if not capability["allowed"]:
            raise ValueError(capability["reason"])

        asset_id = request.get("asset_id")
        registry = self.config.get("asset_registry", {})
        asset = registry.get(asset_id)
        if not asset:
            raise ValueError("FACEBOOK_ASSET_NOT_REGISTERED")

        provider_asset_id = asset.get("provider_asset_id")
        if not provider_asset_id:
            raise ValueError("FACEBOOK_PROVIDER_ASSET_ID_REQUIRED")

        api_base = str(self.config.get("api_base", "")).rstrip("/")
        api_version = str(self.config.get("api_version", "")).strip("/")
        if not api_base or not api_version:
            raise ValueError("FACEBOOK_API_CONFIG_REQUIRED")

        content = request.get("content") or {}
        message = content.get("message")
        if not isinstance(message, str) or not message.strip():
            raise ValueError("FACEBOOK_MESSAGE_REQUIRED")

        return {
            "provider": self.PROVIDER,
            "channel": self.CHANNEL,
            "mode": "CANARY",
            "asset_id": asset_id,
            "provider_asset_id": provider_asset_id,
            "credential_ref": request.get("credential_ref"),
            "operation": "PUBLISH",
            "method": "POST",
            "url": f"{api_base}/{api_version}/{provider_asset_id}/feed",
            "json_body": {
                "message": message,
            },
            "execution_authority": "NONE",
        }

    def execute_delivery(self, prepared: dict, secret_value: str) -> dict:
        if not secret_value:
            return {
                "status": "FAILED",
                "error_code": "CREDENTIAL_SECRET_UNAVAILABLE",
                "retryable": False,
            }

        response = self.transport.request(
            prepared["method"],
            prepared["url"],
            {
                "Authorization": f"Bearer {secret_value}",
                "Accept": "application/json",
            },
            prepared["json_body"],
        )

        status_code = response.get("status_code")
        if isinstance(status_code, int) and 200 <= status_code < 300:
            payload = response.get("json") or {}
            provider_reference = payload.get("id")
            if not provider_reference:
                return {
                    "status": "FAILED",
                    "error_code": "FACEBOOK_PROVIDER_REFERENCE_MISSING",
                    "retryable": False,
                    "status_code": status_code,
                }
            return {
                "status": "SUCCEEDED",
                "provider": self.PROVIDER,
                "channel": self.CHANNEL,
                "provider_reference": provider_reference,
                "status_code": status_code,
                "external_delivery": "CONFIRMED",
                "execution_authority": "NONE",
            }

        normalized = normalize_transport_error(response)
        return {
            "status": "FAILED",
            "provider": self.PROVIDER,
            "channel": self.CHANNEL,
            "error_code": normalized["error_code"],
            "retryable": normalized["retryable"],
            "status_code": normalized.get("status_code"),
            "detail": redact_sensitive(normalized.get("detail", {})),
            "execution_authority": "NONE",
        }

    def normalize_provider_response(self, response: dict) -> dict:
        status_code = response.get("status_code")
        if isinstance(status_code, int) and 200 <= status_code < 300:
            payload = response.get("json") or {}
            return {
                "status": "SUCCEEDED",
                "provider_reference": payload.get("id"),
                "status_code": status_code,
            }

        normalized = normalize_transport_error(response)
        return {
            "status": "FAILED",
            **normalized,
        }

    def classify_provider_error(self, response: dict) -> dict:
        return normalize_transport_error(response)
