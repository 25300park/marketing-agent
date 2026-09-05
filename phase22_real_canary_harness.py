_ALLOWED_TARGETS = {
    ("META", "FACEBOOK"),
    ("META", "INSTAGRAM"),
    ("WORDPRESS", "WORDPRESS"),
}

_REQUIRED_CONFIRMATION = "I_AUTHORIZE_PHASE22_REAL_CANARY"

_SENSITIVE_INPUT_KEYS = {
    "authorization",
    "token",
    "secret",
    "password",
    "cookie",
    "set-cookie",
    "access_token",
    "api_key",
}


def _contains_raw_secret(value):
    if isinstance(value, dict):
        for key, item in value.items():
            if str(key).lower() in _SENSITIVE_INPUT_KEYS and item not in (None, "", "[REDACTED]"):
                return True
            if _contains_raw_secret(item):
                return True
        return False
    if isinstance(value, (list, tuple)):
        return any(_contains_raw_secret(item) for item in value)
    return False


def validate_real_canary_request(request: dict, env: dict, allow_network: bool) -> dict:
    request = dict(request or {})
    env = dict(env or {})

    base = {
        "allowed": False,
        "execution_authority": "NONE",
    }

    if env.get("PHASE22_REAL_CANARY_ENABLED") != "1":
        return {**base, "reason": "REAL_CANARY_NOT_EXPLICITLY_ENABLED"}

    if request.get("mode") != "CANARY":
        return {**base, "reason": "CANARY_MODE_REQUIRED"}

    if request.get("human_confirmation") != _REQUIRED_CONFIRMATION:
        return {**base, "reason": "EXPLICIT_HUMAN_CONFIRMATION_REQUIRED"}

    if allow_network is not True:
        return {**base, "reason": "REAL_NETWORK_NOT_EXPLICITLY_AUTHORIZED"}

    target = (request.get("provider"), request.get("channel"))
    if target not in _ALLOWED_TARGETS:
        return {**base, "reason": "REAL_CANARY_TARGET_NOT_ALLOWED"}

    credential_ref = request.get("credential_ref")
    if not isinstance(credential_ref, str) or not credential_ref.startswith("credref:"):
        return {**base, "reason": "CREDENTIAL_REF_REQUIRED"}

    if _contains_raw_secret(request):
        return {**base, "reason": "RAW_SECRET_INPUT_FORBIDDEN"}

    return {
        "allowed": True,
        "reason": "REAL_CANARY_REQUEST_VALID",
        "provider": request.get("provider"),
        "channel": request.get("channel"),
        "mode": "CANARY",
        "execution_authority": "NONE",
    }


class RealCanaryHarness:
    def __init__(self, env: dict, allow_network: bool, executor):
        self.env = dict(env or {})
        self.allow_network = bool(allow_network)
        self.executor = executor

    def execute(self, request: dict) -> dict:
        validation = validate_real_canary_request(
            request=request,
            env=self.env,
            allow_network=self.allow_network,
        )

        if not validation.get("allowed"):
            return {
                "status": "BLOCKED",
                "reason": validation.get("reason"),
                "execution_authority": "NONE",
            }

        if not callable(self.executor):
            return {
                "status": "BLOCKED",
                "reason": "REAL_CANARY_EXECUTOR_NOT_CONFIGURED",
                "execution_authority": "NONE",
            }

        result = dict(self.executor(dict(request or {})) or {})
        result["execution_authority"] = "NONE"
        return result
