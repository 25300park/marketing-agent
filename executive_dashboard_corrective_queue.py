def build_corrective_action_queue(items):
    rows=[dict(x) for x in (items or []) if str(x.get("readiness") or "").upper()=="READY"]
    rows.sort(key=lambda x:str(x.get("review_id","")))
    return rows
