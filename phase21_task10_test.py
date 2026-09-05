from phase21_idempotency import (
    PHASE21_IDEMPOTENCY_VERSION,
    IdempotencyRegistry,
    canonical_delivery_identity,
)

def ok(value, marker):
    if not value:
        raise AssertionError(marker)
    print(marker, "= PASS")

print("=== PHASE 21 TASK 10 IDEMPOTENCY ===")

ok(
    PHASE21_IDEMPOTENCY_VERSION == "PHASE21_IDEMPOTENCY/v1",
    "P21_10_VERSION",
)

request = {
    "mode": "CANARY",
    "channel": "FACEBOOK",
    "provider": "META",
    "campaign_id": "CMP-1",
    "scope_id": "SCOPE-1",
    "authorization_id": "AUTH-1",
    "content_identity": "CONTENT-001",
}

identity1 = canonical_delivery_identity(request)
identity2 = canonical_delivery_identity(dict(reversed(list(request.items()))))
ok(identity1 == identity2, "P21_10_CANONICAL_ORDER_INDEPENDENT")
ok(len(identity1) == 64, "P21_10_IDENTITY_SHA256")

registry = IdempotencyRegistry()

first = registry.register_delivery_attempt(
    idempotency_key="IDEMP-1",
    request_fingerprint=identity1,
)
ok(first["accepted"] is True, "P21_10_FIRST_ACCEPTED")
ok(first["status"] == "REGISTERED", "P21_10_FIRST_REGISTERED")

repeat = registry.register_delivery_attempt(
    idempotency_key="IDEMP-1",
    request_fingerprint=identity1,
)
ok(repeat["accepted"] is True, "P21_10_REPEAT_ACCEPTED")
ok(repeat["status"] == "IDEMPOTENT_REPLAY", "P21_10_REPEAT_REPLAY")
ok(repeat["logical_delivery_id"] == first["logical_delivery_id"], "P21_10_SAME_LOGICAL_DELIVERY")

conflicting_request = dict(request)
conflicting_request["channel"] = "INSTAGRAM"
identity_conflict = canonical_delivery_identity(conflicting_request)

conflict = registry.register_delivery_attempt(
    idempotency_key="IDEMP-1",
    request_fingerprint=identity_conflict,
)
ok(conflict["accepted"] is False, "P21_10_CONFLICT_BLOCKED")
ok(conflict["status"] == "IDEMPOTENCY_CONFLICT", "P21_10_CONFLICT_STATUS")

second = registry.register_delivery_attempt(
    idempotency_key="IDEMP-2",
    request_fingerprint=identity1,
)
ok(second["accepted"] is True, "P21_10_SECOND_KEY_ACCEPTED")
ok(second["logical_delivery_id"] != first["logical_delivery_id"], "P21_10_SECOND_KEY_DISTINCT")

for missing_key, marker in [
    ("mode", "P21_10_MODE_REQUIRED"),
    ("channel", "P21_10_CHANNEL_REQUIRED"),
    ("provider", "P21_10_PROVIDER_REQUIRED"),
    ("campaign_id", "P21_10_CAMPAIGN_REQUIRED"),
    ("scope_id", "P21_10_SCOPE_REQUIRED"),
    ("authorization_id", "P21_10_AUTH_REQUIRED"),
    ("content_identity", "P21_10_CONTENT_IDENTITY_REQUIRED"),
]:
    broken = dict(request)
    broken[missing_key] = ""
    try:
        canonical_delivery_identity(broken)
    except ValueError:
        print(marker, "= PASS")
    else:
        raise AssertionError(marker)

snapshot = registry.list_entries()
snapshot[0]["request_fingerprint"] = "TAMPER"
snapshot2 = registry.list_entries()
ok(snapshot2[0]["request_fingerprint"] == identity1, "P21_10_COPY_ISOLATION")

print("PHASE21_TASK10 = PASS")
