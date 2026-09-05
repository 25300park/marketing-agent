from phase21_channel_allowlist import (
    PHASE21_CHANNEL_ALLOWLIST_VERSION,
    MODE_RANK,
    build_allowlist_entry,
    is_delivery_allowed,
)

def ok(value, marker):
    if not value:
        raise AssertionError(marker)
    print(marker, "= PASS")

print("=== PHASE 21 TASK 3 CHANNEL ALLOWLIST ===")

ok(
    PHASE21_CHANNEL_ALLOWLIST_VERSION == "PHASE21_CHANNEL_ALLOWLIST/v1",
    "P21_3_VERSION",
)
ok(MODE_RANK == {"MOCK": 0, "CANARY": 1, "LIVE": 2}, "P21_3_MODE_RANK")

missing = is_delivery_allowed(
    None,
    requested_mode="CANARY",
    channel="FACEBOOK",
    provider="META",
    now_iso="2026-08-27T09:30:00+09:00",
    content_class="POST",
    scope_id="CMP-1",
)
ok(missing["allowed"] is False, "P21_3_MISSING_ALLOWLIST_BLOCKED")
ok(missing["reason"] == "ALLOWLIST_REQUIRED", "P21_3_MISSING_ALLOWLIST_REASON")

entry = build_allowlist_entry(
    channel="FACEBOOK",
    provider="META",
    environment="production",
    mode_ceiling="CANARY",
    content_classes=["POST"],
    scope_ids=["CMP-1"],
    effective_at="2026-08-27T09:00:00+09:00",
    expires_at="2026-08-27T10:00:00+09:00",
    evidence_refs=["EV-ALLOW-1"],
    version="ALLOWLIST/v1",
)

ok(len(entry["fingerprint"]) == 64, "P21_3_FINGERPRINT_SHA256")

canary = is_delivery_allowed(
    entry,
    requested_mode="CANARY",
    channel="FACEBOOK",
    provider="META",
    now_iso="2026-08-27T09:30:00+09:00",
    content_class="POST",
    scope_id="CMP-1",
)
ok(canary["allowed"] is True, "P21_3_CANARY_ALLOWED")

live = is_delivery_allowed(
    entry,
    requested_mode="LIVE",
    channel="FACEBOOK",
    provider="META",
    now_iso="2026-08-27T09:30:00+09:00",
    content_class="POST",
    scope_id="CMP-1",
)
ok(live["allowed"] is False, "P21_3_LIVE_ABOVE_CEILING_BLOCKED")
ok(live["reason"] == "MODE_CEILING_EXCEEDED", "P21_3_LIVE_CEILING_REASON")

wrong_channel = is_delivery_allowed(
    entry,
    requested_mode="CANARY",
    channel="INSTAGRAM",
    provider="META",
    now_iso="2026-08-27T09:30:00+09:00",
    content_class="POST",
    scope_id="CMP-1",
)
ok(wrong_channel["allowed"] is False, "P21_3_CHANNEL_MISMATCH_BLOCKED")

wrong_provider = is_delivery_allowed(
    entry,
    requested_mode="CANARY",
    channel="FACEBOOK",
    provider="OTHER",
    now_iso="2026-08-27T09:30:00+09:00",
    content_class="POST",
    scope_id="CMP-1",
)
ok(wrong_provider["allowed"] is False, "P21_3_PROVIDER_MISMATCH_BLOCKED")

wrong_content = is_delivery_allowed(
    entry,
    requested_mode="CANARY",
    channel="FACEBOOK",
    provider="META",
    now_iso="2026-08-27T09:30:00+09:00",
    content_class="VIDEO",
    scope_id="CMP-1",
)
ok(wrong_content["allowed"] is False, "P21_3_CONTENT_CLASS_BLOCKED")

wrong_scope = is_delivery_allowed(
    entry,
    requested_mode="CANARY",
    channel="FACEBOOK",
    provider="META",
    now_iso="2026-08-27T09:30:00+09:00",
    content_class="POST",
    scope_id="CMP-2",
)
ok(wrong_scope["allowed"] is False, "P21_3_SCOPE_BLOCKED")

expired = is_delivery_allowed(
    entry,
    requested_mode="CANARY",
    channel="FACEBOOK",
    provider="META",
    now_iso="2026-08-27T11:00:00+09:00",
    content_class="POST",
    scope_id="CMP-1",
)
ok(expired["allowed"] is False, "P21_3_EXPIRED_BLOCKED")
ok(expired["reason"] == "ALLOWLIST_EXPIRED", "P21_3_EXPIRED_REASON")

future = is_delivery_allowed(
    entry,
    requested_mode="CANARY",
    channel="FACEBOOK",
    provider="META",
    now_iso="2026-08-27T08:30:00+09:00",
    content_class="POST",
    scope_id="CMP-1",
)
ok(future["allowed"] is False, "P21_3_NOT_EFFECTIVE_BLOCKED")

tampered = dict(entry)
tampered["mode_ceiling"] = "LIVE"
tampered_result = is_delivery_allowed(
    tampered,
    requested_mode="LIVE",
    channel="FACEBOOK",
    provider="META",
    now_iso="2026-08-27T09:30:00+09:00",
    content_class="POST",
    scope_id="CMP-1",
)
ok(tampered_result["allowed"] is False, "P21_3_TAMPER_BLOCKED")
ok(tampered_result["reason"] == "ALLOWLIST_FINGERPRINT_MISMATCH", "P21_3_TAMPER_REASON")

repeat = build_allowlist_entry(
    channel="FACEBOOK",
    provider="META",
    environment="production",
    mode_ceiling="CANARY",
    content_classes=["POST"],
    scope_ids=["CMP-1"],
    effective_at="2026-08-27T09:00:00+09:00",
    expires_at="2026-08-27T10:00:00+09:00",
    evidence_refs=["EV-ALLOW-1"],
    version="ALLOWLIST/v1",
)
ok(repeat["fingerprint"] == entry["fingerprint"], "P21_3_DETERMINISTIC")

print("PHASE21_TASK3 = PASS")
