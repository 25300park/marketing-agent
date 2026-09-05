from phase22_credential_boundary import redact_sensitive
from phase22_provider_base import normalize_transport_error


class MetaInstagramAdapter:
    PROVIDER = "META"
    CHANNEL = "INSTAGRAM"

    def __init__(self, transport, config: dict):
        self.transport = transport
        self.config = dict(config or {})

    def validate_provider_capability(self, request: dict) -> dict:
        if request.get("provider") != self.PROVIDER:
            return {"allowed": False, "reason": "INSTAGRAM_PROVIDER_MISMATCH"}
        if request.get("channel") != self.CHANNEL:
            return {"allowed": False, "reason": "INSTAGRAM_CHANNEL_MISMATCH"}
        if request.get("mode") != "CANARY":
            return {"allowed": False, "reason": "INSTAGRAM_CANARY_MODE_REQUIRED"}
        if request.get("operation") != "PUBLISH":
            return {"allowed": False, "reason": "INSTAGRAM_OPERATION_NOT_ALLOWED"}
        if not request.get("credential_ref"):
            return {"allowed": False, "reason": "INSTAGRAM_CREDENTIAL_REF_REQUIRED"}
        return {"allowed": True, "reason": "INSTAGRAM_PROVIDER_CAPABILITY_ALLOWED"}

    def prepare_delivery(self, request: dict) -> dict:
        capability = self.validate_provider_capability(request)
        if not capability["allowed"]:
            raise ValueError(capability["reason"])

        asset_id = request.get("asset_id")
        asset = self.config.get("asset_registry", {}).get(asset_id)
        if not asset:
            raise ValueError("INSTAGRAM_ASSET_NOT_REGISTERED")

        provider_asset_id = asset.get("provider_asset_id")
        if not provider_asset_id:
            raise ValueError("INSTAGRAM_PROVIDER_ASSET_ID_REQUIRED")

        api_base = str(self.config.get("api_base", "")).rstrip("/")
        api_version = str(self.config.get("api_version", "")).strip("/")
        if not api_base or not api_version:
            raise ValueError("INSTAGRAM_API_CONFIG_REQUIRED")

        content = request.get("content") or {}
        media_url = content.get("media_url")
        caption = content.get("caption", "")
        if not isinstance(media_url, str) or not media_url.strip():
            raise ValueError("INSTAGRAM_MEDIA_URL_REQUIRED")
        if not isinstance(caption, str):
            raise ValueError("INSTAGRAM_CAPTION_INVALID")

        root = f"{api_base}/{api_version}/{provider_asset_id}"
        return {
            "provider": self.PROVIDER,
            "channel": self.CHANNEL,
            "mode": "CANARY",
            "asset_id": asset_id,
            "provider_asset_id": provider_asset_id,
            "credential_ref": request.get("credential_ref"),
            "operation": "PUBLISH",
            "media_url": media_url,
            "caption": caption,
            "creation_request": {
                "method": "POST",
                "url": f"{root}/media",
                "json_body": {
                    "image_url": media_url,
                    "caption": caption,
                },
            },
            "publish_url": f"{root}/media_publish",
            "execution_authority": "NONE",
        }

    def _failure(self, response: dict, stage: str) -> dict:
        normalized = normalize_transport_error(response)
        return {
            "status": "FAILED",
            "provider": self.PROVIDER,
            "channel": self.CHANNEL,
            "stage": stage,
            "error_code": normalized["error_code"],
            "retryable": normalized["retryable"],
            "status_code": normalized.get("status_code"),
            "detail": redact_sensitive(normalized.get("detail", {})),
            "execution_authority": "NONE",
        }

    def execute_delivery(self, prepared: dict, secret_value: str) -> dict:
        if not secret_value:
            return {
                "status": "FAILED",
                "provider": self.PROVIDER,
                "channel": self.CHANNEL,
                "stage": "CREDENTIAL",
                "error_code": "CREDENTIAL_SECRET_UNAVAILABLE",
                "retryable": False,
                "execution_authority": "NONE",
            }

        headers = {
            "Authorization": f"Bearer {secret_value}",
            "Accept": "application/json",
        }

        creation = prepared["creation_request"]
        creation_response = self.transport.request(
            creation["method"],
            creation["url"],
            headers,
            creation["json_body"],
        )

        creation_status = creation_response.get("status_code")
        if not (isinstance(creation_status, int) and 200 <= creation_status < 300):
            return self._failure(creation_response, "MEDIA_CREATION")

        creation_payload = creation_response.get("json") or {}
        creation_reference = creation_payload.get("id")
        if not creation_reference:
            return {
                "status": "FAILED",
                "provider": self.PROVIDER,
                "channel": self.CHANNEL,
                "stage": "MEDIA_CREATION",
                "error_code": "INSTAGRAM_CREATION_REFERENCE_MISSING",
                "retryable": False,
                "execution_authority": "NONE",
            }

        publish_response = self.transport.request(
            "POST",
            prepared["publish_url"],
            headers,
            {"creation_id": creation_reference},
        )

        publish_status = publish_response.get("status_code")
        if not (isinstance(publish_status, int) and 200 <= publish_status < 300):
            return self._failure(publish_response, "MEDIA_PUBLISH")

        publish_payload = publish_response.get("json") or {}
        provider_reference = publish_payload.get("id")
        if not provider_reference:
            return {
                "status": "FAILED",
                "provider": self.PROVIDER,
                "channel": self.CHANNEL,
                "stage": "MEDIA_PUBLISH",
                "error_code": "INSTAGRAM_PROVIDER_REFERENCE_MISSING",
                "retryable": False,
                "execution_authority": "NONE",
            }

        return {
            "status": "SUCCEEDED",
            "provider": self.PROVIDER,
            "channel": self.CHANNEL,
            "creation_reference": creation_reference,
            "provider_reference": provider_reference,
            "status_code": publish_status,
            "external_delivery": "CONFIRMED",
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
