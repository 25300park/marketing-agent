def classify_incident(*,failure_code):
    c=str(failure_code or "UNKNOWN").upper()
    if c.startswith("PROVIDER_"): typ="PROVIDER"
    elif c.startswith("CONNECTOR_"): typ="CONNECTOR"
    elif c.startswith("DATABASE_") or c.startswith("PERSISTENCE_"): typ="PERSISTENCE"
    elif c.startswith("AGENT_"): typ="AGENT"
    elif c.startswith("RUNTIME_"): typ="RUNTIME"
    elif c.startswith("SECURITY_") or c.startswith("SECRET_"): typ="SECURITY"
    elif c.startswith("PUBLISH_") or c.startswith("DELIVERY_"): typ="DELIVERY"
    else: typ="UNKNOWN"
    return {"classification_state":"CLASSIFIED" if typ!="UNKNOWN" else "UNKNOWN","incident_type":typ,"failure_code":c}
