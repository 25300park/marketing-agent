import threading


def _as_nonnegative_int(value, default=0):
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return default
    return parsed if parsed >= 0 else default


def _as_nonnegative_float(value, default=0.0):
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return default
    return parsed if parsed >= 0 else default


def preflight_delivery(window: dict, delivery: dict, existing_idempotency=None) -> dict:
    window = dict(window or {})
    delivery = dict(delivery or {})

    if window.get("status") != "ACTIVE":
        return {"ready": False, "reason": "WINDOW_NOT_ACTIVE"}

    if window.get("campaign_id") != delivery.get("campaign_id"):
        return {"ready": False, "reason": "WINDOW_CAMPAIGN_MISMATCH"}

    idempotency_key = delivery.get("idempotency_key")
    content_fingerprint = delivery.get("content_fingerprint")
    if not idempotency_key:
        return {"ready": False, "reason": "IDEMPOTENCY_KEY_REQUIRED"}
    if not content_fingerprint:
        return {"ready": False, "reason": "CONTENT_FINGERPRINT_REQUIRED"}

    if existing_idempotency is not None:
        existing = dict(existing_idempotency or {})
        if existing.get("idempotency_key") != idempotency_key:
            return {"ready": False, "reason": "IDEMPOTENCY_LOOKUP_MISMATCH"}
        if existing.get("content_fingerprint") != content_fingerprint:
            return {"ready": False, "reason": "IDEMPOTENCY_CONFLICT"}
        if existing.get("status") == "SUCCEEDED":
            return {
                "ready": False,
                "reason": "IDEMPOTENT_SUCCESS_EXISTS",
                "provider_reference": existing.get("provider_reference"),
            }
        return {"ready": False, "reason": "IDEMPOTENCY_RESERVATION_EXISTS"}

    max_count = _as_nonnegative_int(window.get("max_publish_count"))
    used_count = _as_nonnegative_int(window.get("used_publish_count"))
    remaining_count = max(0, max_count - used_count)
    if remaining_count <= 0:
        return {"ready": False, "reason": "WINDOW_COUNT_EXHAUSTED"}

    budget_ceiling = _as_nonnegative_float(window.get("budget_ceiling"))
    used_budget = _as_nonnegative_float(window.get("used_budget"))
    estimated_cost = _as_nonnegative_float(delivery.get("estimated_cost"))
    remaining_budget = max(0.0, budget_ceiling - used_budget)

    if estimated_cost > remaining_budget:
        return {"ready": False, "reason": "WINDOW_BUDGET_EXCEEDED"}

    return {
        "ready": True,
        "reason": "PREFLIGHT_READY",
        "remaining_count": remaining_count,
        "remaining_budget": remaining_budget,
    }


class InMemoryDeliveryReservationStore:
    def __init__(self):
        self._lock = threading.Lock()
        self._reservations = {}
        self._reserved_count_by_window = {}
        self._reserved_budget_by_window = {}

    @property
    def reservation_count(self):
        with self._lock:
            return len(self._reservations)

    def reserve(self, window: dict, delivery: dict) -> dict:
        window = dict(window or {})
        delivery = dict(delivery or {})
        window_id = window.get("window_id")
        idempotency_key = delivery.get("idempotency_key")

        if not window_id:
            return {"reserved": False, "reason": "WINDOW_ID_REQUIRED"}
        if not idempotency_key:
            return {"reserved": False, "reason": "IDEMPOTENCY_KEY_REQUIRED"}

        with self._lock:
            existing = self._reservations.get(idempotency_key)
            if existing is not None:
                return {
                    "reserved": False,
                    "reason": "RESERVATION_ALREADY_EXISTS",
                    "reservation": dict(existing),
                }

            max_count = _as_nonnegative_int(window.get("max_publish_count"))
            used_count = _as_nonnegative_int(window.get("used_publish_count"))
            reserved_count = self._reserved_count_by_window.get(window_id, 0)

            if used_count + reserved_count >= max_count:
                return {"reserved": False, "reason": "RESERVATION_COUNT_EXHAUSTED"}

            budget_ceiling = _as_nonnegative_float(window.get("budget_ceiling"))
            used_budget = _as_nonnegative_float(window.get("used_budget"))
            reserved_budget = self._reserved_budget_by_window.get(window_id, 0.0)
            estimated_cost = _as_nonnegative_float(delivery.get("estimated_cost"))

            if used_budget + reserved_budget + estimated_cost > budget_ceiling:
                return {"reserved": False, "reason": "RESERVATION_BUDGET_EXCEEDED"}

            reservation = {
                "window_id": window_id,
                "delivery_intent_id": delivery.get("delivery_intent_id"),
                "idempotency_key": idempotency_key,
                "content_fingerprint": delivery.get("content_fingerprint"),
                "reserved_cost": estimated_cost,
                "status": "RESERVED",
            }
            self._reservations[idempotency_key] = reservation
            self._reserved_count_by_window[window_id] = reserved_count + 1
            self._reserved_budget_by_window[window_id] = reserved_budget + estimated_cost

            return {
                "reserved": True,
                "reason": "RESERVATION_CREATED",
                "reservation": dict(reservation),
            }


def reserve_delivery_slot(store, window: dict, delivery: dict) -> dict:
    if store is None or not hasattr(store, "reserve"):
        raise ValueError("RESERVATION_STORE_REQUIRED")

    preflight = preflight_delivery(
        window=window,
        delivery=delivery,
        existing_idempotency=None,
    )
    if not preflight["ready"]:
        mapping = {
            "WINDOW_COUNT_EXHAUSTED": "RESERVATION_COUNT_EXHAUSTED",
            "WINDOW_BUDGET_EXCEEDED": "RESERVATION_BUDGET_EXCEEDED",
        }
        return {
            "reserved": False,
            "reason": mapping.get(preflight["reason"], preflight["reason"]),
        }

    return store.reserve(window, delivery)
