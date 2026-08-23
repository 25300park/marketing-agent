def build_marketing_health_card(*,health,confidence,drivers):
    return {
        "health":str(health).upper(),
        "confidence":float(confidence or 0),
        "drivers":sorted(set(str(x) for x in (drivers or []))),
        "read_only":True,
    }
