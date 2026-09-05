class RetryPolicy:
    def __init__(self, max_attempts=3):
        try:
            parsed = int(max_attempts)
        except (TypeError, ValueError):
            parsed = 3
        self.max_attempts = parsed if parsed >= 1 else 1


_RETRYABLE_ERRORS = {
    "TRANSIENT_NETWORK",
    "TRANSIENT_PROVIDER_5XX",
    "RATE_LIMITED",
}

_REQUIRED_REVALIDATION_CHECKS = [
    "AUTHORIZATION",
    "WINDOW",
    "KILL_SWITCH",
    "IDEMPOTENCY",
    "PROVIDER_HEALTH",
    "RATE_LIMIT",
    "BUDGET",
]


def classify_retry_decision(error_code: str, attempt_number: int, policy=None) -> dict:
    policy = policy or RetryPolicy()
    try:
        attempt = int(attempt_number)
    except (TypeError, ValueError):
        attempt = 1

    if error_code not in _RETRYABLE_ERRORS:
        return {
            "retry_allowed": False,
            "reason": "NON_RETRYABLE_ERROR",
            "revalidation_required": False,
            "required_checks": [],
        }

    if attempt >= policy.max_attempts:
        return {
            "retry_allowed": False,
            "reason": "MAX_ATTEMPTS_REACHED",
            "revalidation_required": False,
            "required_checks": [],
        }

    return {
        "retry_allowed": True,
        "reason": "RETRY_ELIGIBLE",
        "revalidation_required": True,
        "required_checks": list(_REQUIRED_REVALIDATION_CHECKS),
    }


def reconcile_unknown_outcome(delivery_result: dict, provider_lookup_result=None) -> dict:
    delivery_result = dict(delivery_result or {})
    lookup = None if provider_lookup_result is None else dict(provider_lookup_result or {})

    base = {
        "provider": delivery_result.get("provider"),
        "channel": delivery_result.get("channel"),
        "idempotency_key": delivery_result.get("idempotency_key"),
        "requires_reconciliation": True,
        "retry_allowed": False,
        "blind_repost_allowed": False,
        "execution_authority": "NONE",
    }

    if lookup is None:
        return {
            **base,
            "status": "REQUIRES_HUMAN_REVIEW",
            "reason": "RECONCILIATION_REQUIRED",
        }

    if lookup.get("found") is True:
        return {
            **base,
            "status": "SUCCEEDED",
            "reason": "RECONCILED_PROVIDER_CONFIRMED",
            "provider_reference": (
                None
                if lookup.get("provider_reference") is None
                else str(lookup.get("provider_reference"))
            ),
            "provider_url": lookup.get("provider_url"),
        }

    if lookup.get("found") is False and lookup.get("definitive") is True:
        return {
            **base,
            "status": "REQUIRES_HUMAN_REVIEW",
            "reason": "PROVIDER_CONFIRMED_ABSENCE",
            "fresh_human_authorization_required": True,
        }

    return {
        **base,
        "status": "REQUIRES_HUMAN_REVIEW",
        "reason": "RECONCILIATION_INCONCLUSIVE",
    }
