from phase22_provider_base import normalize_transport_error


class WordPressComAdapter:
    PROVIDER = "WORDPRESS"
    CHANNEL = "WORDPRESS"

    def __init__(self, transport, config: dict):
        self.transport = transport
        self.config = dict(config or {})

    def prepare_delivery(self, request: dict) -> dict:
        api_base = str(self.config.get("api_base") or "").rstrip("/")
        site_id = str(self.config.get("site_id") or "").strip()

        if not api_base or not site_id:
            raise ValueError("WORDPRESS_COM_API_CONFIG_REQUIRED")

        if request.get("provider") != self.PROVIDER:
            raise ValueError("WORDPRESS_PROVIDER_MISMATCH")
        if request.get("channel") != self.CHANNEL:
            raise ValueError("WORDPRESS_CHANNEL_MISMATCH")
        if request.get("mode") != "CANARY":
            raise ValueError("WORDPRESS_CANARY_MODE_REQUIRED")
        if request.get("operation") != "PUBLISH":
            raise ValueError("WORDPRESS_OPERATION_NOT_ALLOWED")

        content = request.get("content") or {}
        title = content.get("title")
        body = content.get("content")
        if not isinstance(title, str) or not title.strip():
            raise ValueError("WORDPRESS_TITLE_REQUIRED")
        if not isinstance(body, str) or not body.strip():
            raise ValueError("WORDPRESS_CONTENT_REQUIRED")

        json_body = {
            "title": title,
            "content": body,
            "status": "publish",
        }
        excerpt = content.get("excerpt")
        if isinstance(excerpt, str) and excerpt.strip():
            json_body["excerpt"] = excerpt

        return {
            "method": "POST",
            "url": f"{api_base}/wp/v2/sites/{site_id}/posts",
            "json_body": json_body,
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

        response = self.transport.request(
            prepared["method"],
            prepared["url"],
            headers,
            prepared["json_body"],
        )

        status_code = response.get("status_code")
        if not (isinstance(status_code, int) and 200 <= status_code < 300):
            normalized = normalize_transport_error(response)
            return {
                "status": "FAILED",
                "provider": self.PROVIDER,
                "channel": self.CHANNEL,
                "stage": "PUBLISH",
                "error_code": normalized["error_code"],
                "retryable": normalized["retryable"],
                "status_code": normalized.get("status_code"),
                "detail": normalized.get("detail", {}),
                "execution_authority": "NONE",
            }

        payload = response.get("json") or {}
        provider_reference = payload.get("id")
        if not provider_reference:
            return {
                "status": "FAILED",
                "provider": self.PROVIDER,
                "channel": self.CHANNEL,
                "stage": "PUBLISH",
                "error_code": "WORDPRESS_PROVIDER_REFERENCE_MISSING",
                "retryable": False,
                "execution_authority": "NONE",
            }

        return {
            "status": "SUCCEEDED",
            "provider": self.PROVIDER,
            "channel": self.CHANNEL,
            "provider_reference": provider_reference,
            "provider_url": payload.get("link"),
            "status_code": status_code,
            "external_delivery": "CONFIRMED",
            "execution_authority": "NONE",
        }
