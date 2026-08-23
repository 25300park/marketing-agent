def detect_mapping_conflict(rows):
    by_command={}
    for r in rows or []:
        cid=str(r.get("source_command_id",""))
        pair=(str(r.get("work_type","")),str(r.get("target_agent","")))
        if cid in by_command and by_command[cid]!=pair:
            return {"conflict":True,"code":"MAPPING_CONFLICT"}
        by_command[cid]=pair
    return {"conflict":False,"code":None}
