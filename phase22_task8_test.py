from phase22_preflight_reservation import (
    InMemoryDeliveryReservationStore,
    preflight_delivery,
    reserve_delivery_slot,
)


def _window():
    return {
        "window_id": "window-001",
        "campaign_id": "campaign-001",
        "status": "ACTIVE",
        "max_publish_count": 2,
        "used_publish_count": 0,
        "budget_ceiling": 100.0,
        "used_budget": 10.0,
    }


def _delivery():
    return {
        "delivery_intent_id": "delivery-001",
        "campaign_id": "campaign-001",
        "idempotency_key": "idem-001",
        "content_fingerprint": "content-fp-001",
        "estimated_cost": 5.0,
    }


def test_preflight_ready_when_idempotency_count_and_budget_are_safe():
    result = preflight_delivery(
        window=_window(),
        delivery=_delivery(),
        existing_idempotency=None,
    )

    assert result["ready"] is True
    assert result["reason"] == "PREFLIGHT_READY"
    assert result["remaining_count"] == 2
    assert result["remaining_budget"] == 90.0


def test_preflight_blocks_idempotency_conflict_fail_closed():
    existing = {
        "idempotency_key": "idem-001",
        "content_fingerprint": "different-content-fp",
        "status": "SUCCEEDED",
    }

    result = preflight_delivery(
        window=_window(),
        delivery=_delivery(),
        existing_idempotency=existing,
    )

    assert result["ready"] is False
    assert result["reason"] == "IDEMPOTENCY_CONFLICT"


def test_preflight_reuses_same_success_without_new_reservation():
    existing = {
        "idempotency_key": "idem-001",
        "content_fingerprint": "content-fp-001",
        "status": "SUCCEEDED",
        "provider_reference": "provider-post-001",
    }

    result = preflight_delivery(
        window=_window(),
        delivery=_delivery(),
        existing_idempotency=existing,
    )

    assert result["ready"] is False
    assert result["reason"] == "IDEMPOTENT_SUCCESS_EXISTS"
    assert result["provider_reference"] == "provider-post-001"


def test_preflight_blocks_exhausted_count_and_budget():
    exhausted = _window()
    exhausted["used_publish_count"] = 2

    count_result = preflight_delivery(
        window=exhausted,
        delivery=_delivery(),
        existing_idempotency=None,
    )
    assert count_result["ready"] is False
    assert count_result["reason"] == "WINDOW_COUNT_EXHAUSTED"

    budget_delivery = _delivery()
    budget_delivery["estimated_cost"] = 95.0

    budget_result = preflight_delivery(
        window=_window(),
        delivery=budget_delivery,
        existing_idempotency=None,
    )
    assert budget_result["ready"] is False
    assert budget_result["reason"] == "WINDOW_BUDGET_EXCEEDED"


def test_reservation_is_atomic_for_same_idempotency_key():
    store = InMemoryDeliveryReservationStore()
    window = _window()
    delivery = _delivery()

    first = reserve_delivery_slot(store, window, delivery)
    second = reserve_delivery_slot(store, window, delivery)

    assert first["reserved"] is True
    assert first["reason"] == "RESERVATION_CREATED"
    assert second["reserved"] is False
    assert second["reason"] == "RESERVATION_ALREADY_EXISTS"
    assert store.reservation_count == 1


def test_reservation_does_not_exceed_count_or_budget():
    store = InMemoryDeliveryReservationStore()
    window = _window()
    window["max_publish_count"] = 1
    window["budget_ceiling"] = 15.0
    window["used_budget"] = 10.0

    first = reserve_delivery_slot(store, window, _delivery())
    assert first["reserved"] is True

    second_delivery = _delivery()
    second_delivery["delivery_intent_id"] = "delivery-002"
    second_delivery["idempotency_key"] = "idem-002"

    second = reserve_delivery_slot(store, window, second_delivery)
    assert second["reserved"] is False
    assert second["reason"] == "RESERVATION_COUNT_EXHAUSTED"


if __name__ == "__main__":
    test_preflight_ready_when_idempotency_count_and_budget_are_safe()
    test_preflight_blocks_idempotency_conflict_fail_closed()
    test_preflight_reuses_same_success_without_new_reservation()
    test_preflight_blocks_exhausted_count_and_budget()
    test_reservation_is_atomic_for_same_idempotency_key()
    test_reservation_does_not_exceed_count_or_budget()
    print("PHASE22_TASK8 = PASS")
