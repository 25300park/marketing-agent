def classify_publish_verification_state(**checks):
    if not checks.get("eligible"):
        state="BLOCKED"
    elif not checks.get("readback_ok"):
        state="FAILED"
    elif not checks.get("resource_found"):
        state="FAILED"
    elif not all(bool(checks.get(k)) for k in ("target_match","channel_match","payload_match")):
        state="MISMATCH"
    elif not checks.get("provider_healthy"):
        state="FAILED"
    else:
        state="VERIFIED"
    return {"verification_state":state}
