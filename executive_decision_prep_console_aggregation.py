from copy import deepcopy
def aggregate_decision_preparation_console(decisions):
    rows=[deepcopy(x) for x in (decisions or [])]
    rows.sort(key=lambda x:str(x.get("decision_id","")))
    return {
        "decisions":rows,
        "summary":{
            "total_decisions":len(rows),
            "ready_decisions":sum(1 for x in rows if str(x.get("readiness") or "").upper()=="READY_FOR_HUMAN_DECISION"),
            "blocked_decisions":sum(1 for x in rows if str(x.get("readiness") or "").upper()=="BLOCKED"),
            "degraded_decisions":sum(1 for x in rows if str(x.get("readiness") or "").upper()=="DEGRADED"),
            "incomplete_decisions":sum(1 for x in rows if str(x.get("readiness") or "").upper()=="INCOMPLETE"),
        },
        "decision_generation_performed":False,
        "readiness_reclassification_performed":False,
        "confidence_mutation_performed":False,
        "risk_recalculation_performed":False,
        "auto_selection_performed":False,
        "auto_approval_performed":False,
    }
