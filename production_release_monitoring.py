def evaluate_monitoring_readiness(*,health_monitoring_ready,incident_classification_ready,alerts_ready,recovery_packet_ready,audit_ready,auto_recovery_enabled):
    ok=all((health_monitoring_ready,incident_classification_ready,alerts_ready,recovery_packet_ready,audit_ready)) and auto_recovery_enabled is False
    return {"monitoring_state":"PASS" if ok else "BLOCKED","auto_recovery_enabled":bool(auto_recovery_enabled)}
