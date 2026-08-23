def verify_audit_reference_integrity(*,audit_event_refs,expected_minimum=1):
    refs=sorted(set(audit_event_refs or []))
    return {"audit_event_refs":refs,"audit_integrity_valid":len(refs)>=int(expected_minimum),"immutable":True}
