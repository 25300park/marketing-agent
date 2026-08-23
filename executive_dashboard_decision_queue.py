def build_pending_decision_queue(decisions):
    rows=[dict(x) for x in (decisions or []) if str(x.get("readiness") or "").upper()=="READY"]
    rows.sort(key=lambda x:(int(x.get("priority") or 9999),str(x.get("decision_id",""))))
    return rows
