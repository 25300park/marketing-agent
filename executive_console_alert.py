def build_console_alert(*,alert_id,severity,message,source_ref):
    sev=str(severity or "INFO").upper()
    return {"alert_id":str(alert_id),"severity":sev,"message":str(message),"source_ref":str(source_ref),"acknowledgement_required":sev in ("WARNING","CRITICAL"),"execution_authority":"NONE"}
