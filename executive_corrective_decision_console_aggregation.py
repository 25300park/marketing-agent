from copy import deepcopy
def aggregate_corrective_decision_console(decisions):
    rows=[deepcopy(x) for x in (decisions or [])]
    rows.sort(key=lambda x:str(x.get("corrective_decision_id","")))
    return {
        "decisions":rows,
        "summary":{
            "total_decisions":len(rows),
            "approved_decisions":sum(1 for x in rows if str(x.get("decision_state") or "").upper()=="APPROVED"),
            "rejected_decisions":sum(1 for x in rows if str(x.get("decision_state") or "").upper()=="REJECTED"),
            "deferred_decisions":sum(1 for x in rows if str(x.get("decision_state") or "").upper()=="DEFERRED"),
        },
        "execution_authority":"NONE",
    }
