def detect_agent_duplicates(rows):
    ids={}; targets={}; services={}
    for x in rows or []:
        aid=str(x.get("agent_id","")).upper(); rt=str(x.get("runtime_target","")); sr=str(x.get("service_ref",""))
        if aid in ids and (ids[aid].get("runtime_target")!=rt or ids[aid].get("service_ref")!=sr):
            return {"duplicate_blocked":True,"conflict_code":"AGENT_MAPPING_CONFLICT"}
        if rt and rt in targets and targets[rt]!=aid:
            return {"duplicate_blocked":True,"conflict_code":"RUNTIME_TARGET_DUPLICATE"}
        if sr and sr in services and services[sr]!=aid:
            return {"duplicate_blocked":True,"conflict_code":"SERVICE_REF_CONFLICT"}
        ids[aid]=x; targets[rt]=aid; services[sr]=aid
    return {"duplicate_blocked":False,"conflict_code":None}
