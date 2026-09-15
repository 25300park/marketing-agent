def recheck_authorization_evidence(**groups):
    normalized={k:sorted(set(v or [])) for k,v in groups.items()}
    return {**normalized,"evidence_complete":all(bool(v) for v in normalized.values()),"immutable":True}
