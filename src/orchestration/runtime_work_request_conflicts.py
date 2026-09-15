def detect_work_request_conflict(rows):
    by_key={}
    for r in rows or []:
        k=str(r.get("idempotency_key") or "")
        rid=str(r.get("runtime_request_id") or "")
        if k and k in by_key and by_key[k]!=rid:
            return {"duplicate_blocked":True,"conflict":True,"code":"DUPLICATE_WORK_REQUEST_BLOCKED"}
        if k: by_key[k]=rid
    return {"duplicate_blocked":False,"conflict":False,"code":None}
