from copy import deepcopy
def aggregate_outcome_console(cases):
    rows=[deepcopy(x) for x in (cases or [])]
    rows.sort(key=lambda x:str(x.get("case_id","")))
    return {"cases":rows,"summary":{
        "total_cases":len(rows),
        "effective_cases":sum(1 for x in rows if str(x.get("effectiveness") or "").upper()=="EFFECTIVE"),
        "partial_cases":sum(1 for x in rows if str(x.get("effectiveness") or "").upper()=="PARTIAL"),
        "ineffective_cases":sum(1 for x in rows if str(x.get("effectiveness") or "").upper()=="INEFFECTIVE"),
        "review_required_cases":sum(1 for x in rows if str(x.get("followup_trigger") or "").upper()=="REVIEW_REQUIRED"),
        "escalation_required_cases":sum(1 for x in rows if str(x.get("followup_trigger") or "").upper()=="ESCALATION_REQUIRED")
    },"execution_authority":"NONE"}
