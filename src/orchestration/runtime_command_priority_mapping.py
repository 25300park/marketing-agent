MAP={"LOW":25,"NORMAL":50,"HIGH":75,"CRITICAL":100}
def map_task_priority(priority):
    p=str(priority or "NORMAL").upper()
    return {"priority":MAP.get(p,50),"priority_label":p}
