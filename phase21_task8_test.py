from phase21_live_receipt import (
    PHASE21_LIVE_RECEIPT_VERSION,
    LiveReceiptStore,
)

def ok(value, marker):
    if not value:
        raise AssertionError(marker)
    print(marker, "= PASS")

print("=== PHASE 21 TASK 8 IMMUTABLE LIVE RECEIPT ===")

ok(
    PHASE21_LIVE_RECEIPT_VERSION == "PHASE21_LIVE_RECEIPT/v1",
    "P21_8_VERSION",
)

store = LiveReceiptStore()

payload = dict(
    campaign_id="CMP-1",
    scope_id="SCOPE-1",
    mode="CANARY",
    channel="FACEBOOK",
    provider="META",
    authorization_id="AUTH-1",
    idempotency_key="IDEMP-1",
    requested_at="2026-08-27T17:30:00+09:00",
    completed_at="2026-08-27T17:30:01+09:00",
    external_delivery="NO_EXTERNAL_DELIVERY",
    provider_reference=None,
    safety_policy_version="P21-SAFETY/v1",
    lineage_refs=["LIN-1"],
    evidence_refs=["EV-1"],
)

r1 = store.create_live_receipt(**payload)
ok(r1["receipt_id"].startswith("P21R-"), "P21_8_ID_PREFIX")
ok(len(r1["fingerprint"]) == 64, "P21_8_FINGERPRINT_SHA256")
ok(r1["mode"] == "CANARY", "P21_8_MODE")
ok(r1["external_delivery"] == "NO_EXTERNAL_DELIVERY", "P21_8_NO_EXTERNAL_DELIVERY")
ok(r1["execution_authority"] == "NONE", "P21_8_NO_EXECUTION_AUTHORITY")

r2 = store.create_live_receipt(**payload)
ok(r2["receipt_id"] == r1["receipt_id"], "P21_8_IDEMPOTENT_ID")
ok(len(store.list_live_receipts()) == 1, "P21_8_IDEMPOTENT_SINGLE_RECORD")

fetched = store.get_live_receipt(r1["receipt_id"])
ok(fetched["fingerprint"] == r1["fingerprint"], "P21_8_GET_BY_ID")

fetched["channel"] = "TAMPER"
again = store.get_live_receipt(r1["receipt_id"])
ok(again["channel"] == "FACEBOOK", "P21_8_COPY_ISOLATION")

payload2 = dict(payload)
payload2["idempotency_key"] = "IDEMP-2"
payload2["requested_at"] = "2026-08-27T17:31:00+09:00"
payload2["completed_at"] = "2026-08-27T17:31:01+09:00"
r3 = store.create_live_receipt(**payload2)
ok(r3["receipt_id"] != r1["receipt_id"], "P21_8_DISTINCT_RECEIPT")
ok(len(store.list_live_receipts()) == 2, "P21_8_APPEND_ONLY")

conflict = dict(payload)
conflict["channel"] = "INSTAGRAM"
try:
    store.create_live_receipt(**conflict)
except ValueError as exc:
    ok("IDEMPOTENCY_CONFLICT" in str(exc), "P21_8_CONFLICT_REJECTED")
else:
    raise AssertionError("P21_8_CONFLICT_REJECTED")

for forbidden in ("secret", "token", "api_key", "password", "authorization_header"):
    ok(forbidden not in r1, f"P21_8_NO_{forbidden.upper()}_FIELD")

print("PHASE21_TASK8 = PASS")
