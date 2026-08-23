def evaluate_phase9_readiness(**checks):
    vals=[bool(v) for v in checks.values()]
    state="READY" if vals and all(vals) else "BLOCKED"
    return {"readiness_state":state,"checks":dict(checks)}
