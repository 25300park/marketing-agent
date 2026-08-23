def build_system_health_console(**components):
    vals=[str(v).upper() for v in components.values()]
    if all(v=="HEALTHY" for v in vals): health="HEALTHY"
    elif any(v in ("INCIDENT","BLOCKED","UNHEALTHY") for v in vals): health="INCIDENT"
    else: health="DEGRADED"
    return {"console_state":"READY","health_state":health,"components":dict(components)}
