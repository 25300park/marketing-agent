def build_evidence_freshness_summary(states):
    normalized=[str(x or "UNKNOWN").upper() for x in (states or [])]
    return {
        "fresh":normalized.count("FRESH"),
        "stale":normalized.count("STALE"),
        "expired":normalized.count("EXPIRED"),
        "unknown":normalized.count("UNKNOWN"),
        "total":len(normalized),
    }
