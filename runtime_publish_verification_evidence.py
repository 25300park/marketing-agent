def bind_verification_evidence(**groups):
    normalized={}
    for k,v in groups.items():
        normalized[k]=sorted(set(v or []))
    required=("execution_evidence_refs","provider_readback_refs","verification_findings")
    complete=all(bool(normalized.get(k)) for k in required)
    return {**normalized,"evidence_complete":complete,"immutable":True}
