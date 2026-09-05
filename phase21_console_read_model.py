PHASE21_CONSOLE_READ_MODEL_VERSION = "PHASE21_CONSOLE_READ_MODEL/v1"

def build_phase21_console_view(data: dict) -> dict:
    data = dict(data or {})
    return {
        "version": PHASE21_CONSOLE_READ_MODEL_VERSION,
        "mode": data.get("current_mode", "UNKNOWN"),
        "readiness": data.get("readiness", "UNKNOWN"),
        "authorization_state": data.get("authorization_state", "UNKNOWN"),
        "channel_provider_eligibility": data.get("channel_provider_eligibility", "UNKNOWN"),
        "kill_switch": data.get("kill_switch", "UNKNOWN"),
        "canary_status": data.get("canary_status", "UNKNOWN"),
        "latest_receipt": data.get("latest_receipt"),
        "audit_status": data.get("audit_status", "UNKNOWN"),
        "read_only": True,
        "mutation_allowed": False,
        "execution_authority": "NONE",
        "external_delivery": "NO_EXTERNAL_DELIVERY",
    }
