def build_outcome_review_queue(outcomes):
    rows=[dict(x) for x in (outcomes or []) if str(x.get("followup_trigger") or "").upper() in ("REVIEW_REQUIRED","ESCALATION_REQUIRED")]
    rows.sort(key=lambda x:(0 if str(x.get("followup_trigger") or "").upper()=="ESCALATION_REQUIRED" else 1,str(x.get("case_id",""))))
    return rows
