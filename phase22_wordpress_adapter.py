import base64

from phase22_credential_boundary import redact_sensitive
from phase22_provider_base import normalize_transport_error


class WordPressAdapter:
    PROVIDER = "WORDPRESS"
    CHANNEL = "WORDPRESS"

    def __init__(self, transport, config: dict):
        self.transport = transport
        self.config = dict(config or {})

    def validate_provider_capability(self, request: dict) -> dict:
        if request.get("provider") != self.PROVIDER:
            return {"allowed": False, "reason": "WORDPRESS_PROVIDER_MISMATCH"}
        if request.get("channel") != self.CHANNEL:
            return {"allowed": False, "reason": "WORDPRESS_CHANNEL_MISMATCH"}
        if request.get("mode") != "CANARY":
            return {"allowed": False, "reason": "WORDPRESS_CANARY_MODE_REQUIRED"}
        if request.get("operation") != "PUBLISH":
            return {"allowed": False, "reason": "WORDPRESS_OPERATION_NOT_ALLOWED"}
        if not request.get("credential_ref"):
            return {"allowed": False, "reason": "WORDPRESS_CREDENTIAL_REF_REQUIRED"}
        return {"allowed": True, "reason": "WORDPRESS_PROVIDER_CAPABILITY_ALLOWED"}

    def prepare_delivery(self, request: dict) -> dict:
        capability = self.validate_provider_capability(request)
        if not capability["allowed"]:
            raise ValueError(capability["reason"])

        asset_id = request.get("asset_id")
        asset = self.config.get("asset_registry", {}).get(asset_id)
        if not asset:
            raise ValueError("WORDPRESS_SITE_NOT_REGISTERED")

        site_origin = str(asset.get("site_origin", "")).rstrip("/")
        posts_path = str(asset.get("posts_path", "")).strip()
        if not site_origin or not posts_path:
            raise ValueError("WORDPRESS_SITE_CONFIG_REQUIRED")

        content = request.get("content") or {}
        title = content.get("title")
        body = content.get("content")
        excerpt = content.get("excerpt", "")
        if not isinstance(title, str) or not title.strip():
            raise ValueError("WORDPRESS_TITLE_REQUIRED")
        if not isinstance(body, str) or not body.strip():
            raise ValueError("WORDPRESS_CONTENT_REQUIRED")

        if not posts_path.startswith("/"):
            posts_path = "/" + posts_path

        return {
            "provider": self.PROVIDER,
            "channel": self.CHANNEL,
            "mode": "CANARY",
            "asset_id": asset_id,
            "credential_ref": request.get("credential_ref"),
            "operation": "PUBLISH",
            "method": "POST",
            "url": site_origin + posts_path,
            "json_body": {
                "title": title,
                "content": body,
                "excerpt": excerpt,
                "status": "publish",
            },
            "execution_authority": "NONE",
        }

    def execute_delivery(self, prepared: dict, secret_value: str) -> dict:
        if not secret_value:
            return {
                "status": "FAILED",
                "provider": self.PROVIDER,
                "channel": self.CHANNEL,
                "error_code": "CREDENTIAL_SECRET_UNAVAILABLE",
                "retryable": False,
                "execution_authority": "NONE",
            }

        encoded = base64.b64encode(secret_value.encode("utf-8")).decode("ascii")
        response = self.transport.request(
            prepared["method"],
            prepared["url"],
            {
                "Authorization": f"Basic {encoded}",
                "Accept": "application/json",
            },
            prepared["json_body"],
        )

        status_code = response.get("status_code")
        if isinstance(status_code, int) and 200 <= status_code < 300:
            payload = response.get("json") or {}
            provider_reference = payload.get("id")
            if provider_reference is None:
                return {
                    "status": "FAILED",
                    "provider": self.PROVIDER,
                    "channel": self.CHANNEL,
                    "error_code": "WORDPRESS_PROVIDER_REFERENCE_MISSING",
                    "retryable": False,
                    "status_code": status_code,
                    "execution_authority": "NONE",
                }

            return {
                "status": "SUCCEEDED",
                "provider": self.PROVIDER,
                "channel": self.CHANNEL,
                "provider_reference": str(provider_reference),
                "provider_url": payload.get("link"),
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
                "provider_reference": (
                    None if payload.get("id") is None else str(payload.get("id"))
                ),
                "provider_url": payload.get("link"),
                "status_code": status_code,
            }

        normalized = normalize_transport_error(response)
        return {
            "status": "FAILED",
            **normalized,
        }

    def classify_provider_error(self, response: dict) -> dict:
        return normalize_transport_error(response)
