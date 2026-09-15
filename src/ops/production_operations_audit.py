ALLOWED={"HEALTH_DEGRADED","INCIDENT_OPENED","INCIDENT_ESCALATED","INCIDENT_ACKNOWLEDGED","RECOVERY_ELIGIBLE","RECOVERY_BLOCKED","RECOVERY_PREPARED","INCIDENT_RESOLVED"}
def build_operations_audit_event(*,event_type,incident_id,component,severity,evidence_refs):
    e=str(event_type or "").upper()
    if e not in ALLOWED: raise ValueError("INVALID_OPERATIONS_AUDIT_EVENT")
    return {"event_type":e,"incident_id":incident_id,"component":component,"severity":severity,"evidence_refs":sorted(set(evidence_refs or [])),"immutable":True,"secret_value_stored":False}
