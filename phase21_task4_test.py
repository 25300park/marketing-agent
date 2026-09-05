from phase21_provider_capability import (
    PHASE21_PROVIDER_CAPABILITY_VERSION,
    build_provider_capability,
    evaluate_provider_capability,
)

def ok(value, marker):
    if not value:
        raise AssertionError(marker)
    print(marker, "= PASS")

print("=== PHASE 21 TASK 4 PROVIDER CAPABILITY ===")

ok(
    PHASE21_PROVIDER_CAPABILITY_VERSION == "PHASE21_PROVIDER_CAPABILITY/v1",
    "P21_4_VERSION",
)

safe = build_provider_capability(
    provider="META",
    environment="production",
    supported_modes=["MOCK", "CANARY"],
    credential_ref="credref:meta-production-01",
    health_state="HEALTHY",
    evidence_refs=["EV-PROVIDER-1"],
)

ok(safe["provider"] == "META", "P21_4_PROVIDER")
ok(safe["credential_ref"] == "credref:meta-production-01", "P21_4_OPAQUE_CREDENTIAL_REF")
ok(len(safe["fingerprint"]) == 64, "P21_4_FINGERPRINT_SHA256")

canary = evaluate_provider_capability(safe, "CANARY")
ok(canary["ready"] is True, "P21_4_CANARY_READY")
ok(canary["state"] == "READY", "P21_4_CANARY_STATE_READY")

live = evaluate_provider_capability(safe, "LIVE")
ok(live["ready"] is False, "P21_4_LIVE_UNSUPPORTED_BLOCKED")
ok(live["state"] == "BLOCKED", "P21_4_LIVE_BLOCKED_STATE")
ok(live["reason"] == "MODE_NOT_SUPPORTED", "P21_4_LIVE_BLOCKED_REASON")

unknown_health = build_provider_capability(
    provider="META",
    environment="production",
    supported_modes=["MOCK", "CANARY", "LIVE"],
    credential_ref="credref:meta-production-01",
    health_state="UNKNOWN",
    evidence_refs=["EV-PROVIDER-2"],
)
unknown = evaluate_provider_capability(unknown_health, "CANARY")
ok(unknown["ready"] is False, "P21_4_UNKNOWN_HEALTH_NOT_READY")
ok(unknown["state"] == "UNKNOWN", "P21_4_UNKNOWN_HEALTH_STATE")

degraded_health = build_provider_capability(
    provider="META",
    environment="production",
    supported_modes=["MOCK", "CANARY"],
    credential_ref="credref:meta-production-01",
    health_state="DEGRADED",
    evidence_refs=["EV-PROVIDER-3"],
)
degraded = evaluate_provider_capability(degraded_health, "CANARY")
ok(degraded["ready"] is False, "P21_4_DEGRADED_NOT_READY")
ok(degraded["state"] == "DEGRADED", "P21_4_DEGRADED_STATE")

missing_evidence = build_provider_capability(
    provider="META",
    environment="production",
    supported_modes=["MOCK", "CANARY"],
    credential_ref="credref:meta-production-01",
    health_state="HEALTHY",
    evidence_refs=[],
)
missing = evaluate_provider_capability(missing_evidence, "CANARY")
ok(missing["ready"] is False, "P21_4_MISSING_EVIDENCE_BLOCKED")

bad_refs = [
    "plain-secret-value",
    "sk-live-secret",
    "Bearer abcdef",
]
for value in bad_refs:
    try:
        build_provider_capability(
            provider="META",
            environment="production",
            supported_modes=["MOCK", "CANARY"],
            credential_ref=value,
            health_state="HEALTHY",
            evidence_refs=["EV-X"],
        )
    except ValueError:
        pass
    else:
        raise AssertionError("P21_4_SECRET_VALUE_REJECTED")
print("P21_4_SECRET_VALUE_REJECTED = PASS")

tampered = dict(safe)
tampered["supported_modes"] = ["MOCK", "CANARY", "LIVE"]
tampered_result = evaluate_provider_capability(tampered, "LIVE")
ok(tampered_result["ready"] is False, "P21_4_TAMPER_BLOCKED")
ok(tampered_result["reason"] == "PROVIDER_FINGERPRINT_MISMATCH", "P21_4_TAMPER_REASON")

repeat = build_provider_capability(
    provider="META",
    environment="production",
    supported_modes=["MOCK", "CANARY"],
    credential_ref="credref:meta-production-01",
    health_state="HEALTHY",
    evidence_refs=["EV-PROVIDER-1"],
)
ok(repeat["fingerprint"] == safe["fingerprint"], "P21_4_DETERMINISTIC")

for forbidden in ("secret", "token", "api_key", "authorization", "password"):
    ok(forbidden not in safe, f"P21_4_NO_{forbidden.upper()}_FIELD")

print("PHASE21_TASK4 = PASS")
