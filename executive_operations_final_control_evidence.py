def validate_evidence_completeness(*,required_refs,observed_refs):
    req=set(required_refs or []); obs=set(observed_refs or [])
    return {"required_refs":sorted(req),"observed_refs":sorted(obs),"evidence_complete":req.issubset(obs)}
