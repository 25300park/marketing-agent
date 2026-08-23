import hashlib
def correlate_incident(*,component,component_id,failure_code,existing_incident,occurred_at):
    key=f"{component}:{component_id}:{failure_code}".upper()
    if existing_incident:
        return {"correlation_state":"CORRELATED","incident_id":existing_incident.get("incident_id"),"correlation_key":key,"occurrence_count":int(existing_incident.get("occurrence_count") or 0)+1,"first_seen_at":existing_incident.get("first_seen_at"),"last_seen_at":occurred_at}
    incident_id=hashlib.sha256((key+str(occurred_at)).encode()).hexdigest()[:16]
    return {"correlation_state":"NEW","incident_id":incident_id,"correlation_key":key,"occurrence_count":1,"first_seen_at":occurred_at,"last_seen_at":occurred_at}
