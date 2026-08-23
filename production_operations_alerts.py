def build_operational_alert(*,alert_type,component,severity,state,incident_required):
    s=str(state or "UNKNOWN").upper()
    return {"alert_type":alert_type,"component":component,"severity":severity,"alert_state":s,"incident_required":bool(incident_required),"incident_created_automatically":False}
