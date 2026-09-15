def validate_audit_completeness(*,required_events,observed_events):
    req=set(required_events or []); obs=set(observed_events or [])
    return {"audit_complete":req.issubset(obs),"missing_events":sorted(req-obs)}
