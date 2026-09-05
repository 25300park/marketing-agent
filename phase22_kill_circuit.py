class KillSwitchRegistry:
    def __init__(self):
        self._active = {}

    def activate(self, scope_type: str, scope_value: str, reason=""):
        key = (str(scope_type), str(scope_value))
        self._active[key] = {
            "scope_type": str(scope_type),
            "scope_value": str(scope_value),
            "reason": str(reason or ""),
            "active": True,
        }
        return dict(self._active[key])

    def deactivate(self, scope_type: str, scope_value: str):
        key = (str(scope_type), str(scope_value))
        entry = self._active.get(key)
        if entry is None:
            return False
        entry["active"] = False
        return True

    def match(self, delivery: dict):
        delivery = dict(delivery or {})
        checks = [
            ("GLOBAL", "*"),
            ("PROVIDER", str(delivery.get("provider"))),
            ("CHANNEL", str(delivery.get("channel"))),
            ("CAMPAIGN", str(delivery.get("campaign_id"))),
        ]
        for scope_type, scope_value in checks:
            entry = self._active.get((scope_type, scope_value))
            if entry and entry.get("active"):
                return dict(entry)
        return None


class CircuitBreakerRegistry:
    SECURITY_SENSITIVE_ERRORS = {
        "AUTHENTICATION_FAILED",
        "AUTHORIZATION_FAILED",
        "CREDENTIAL_SCOPE_MISMATCH",
    }

    def __init__(self, failure_threshold=3):
        try:
            threshold = int(failure_threshold)
        except (TypeError, ValueError):
            threshold = 3
        self.failure_threshold = max(1, threshold)
        self._states = {}

    def _key(self, provider, channel):
        return (str(provider), str(channel))

    def _ensure(self, provider, channel):
        key = self._key(provider, channel)
        if key not in self._states:
            self._states[key] = {
                "provider": str(provider),
                "channel": str(channel),
                "state": "CLOSED",
                "failure_count": 0,
                "reason": None,
                "last_error_code": None,
            }
        return self._states[key]

    def get_state(self, provider, channel):
        return dict(self._ensure(provider, channel))

    def record_failure(self, provider, channel, error_code):
        state = self._ensure(provider, channel)
        state["last_error_code"] = error_code

        if error_code in self.SECURITY_SENSITIVE_ERRORS:
            state["state"] = "OPEN"
            state["reason"] = "SECURITY_SENSITIVE_FAILURE"
            state["failure_count"] = max(
                state.get("failure_count", 0),
                self.failure_threshold,
            )
            return dict(state)

        state["failure_count"] = int(state.get("failure_count", 0)) + 1
        if state["failure_count"] >= self.failure_threshold:
            state["state"] = "OPEN"
            state["reason"] = "FAILURE_THRESHOLD_REACHED"
        return dict(state)

    def record_success(self, provider, channel):
        state = self._ensure(provider, channel)
        if state.get("state") == "CLOSED":
            state["failure_count"] = 0
            state["reason"] = None
            state["last_error_code"] = None
        return dict(state)


def evaluate_delivery_safety_gate(
    delivery: dict,
    kill_switches,
    circuit_breakers,
) -> dict:
    delivery = dict(delivery or {})

    matched = kill_switches.match(delivery)
    if matched is not None:
        return {
            "allowed": False,
            "reason": "KILL_SWITCH_ACTIVE",
            "matched_scope": matched.get("scope_type"),
            "matched_scope_value": matched.get("scope_value"),
            "execution_authority": "NONE",
        }

    state = circuit_breakers.get_state(
        delivery.get("provider"),
        delivery.get("channel"),
    )
    if state.get("state") == "OPEN":
        return {
            "allowed": False,
            "reason": "CIRCUIT_BREAKER_OPEN",
            "circuit_state": state,
            "execution_authority": "NONE",
        }

    return {
        "allowed": True,
        "reason": "SAFETY_GATE_ALLOWED",
        "execution_authority": "NONE",
    }
