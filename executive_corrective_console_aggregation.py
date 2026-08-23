from copy import deepcopy
def aggregate_corrective_console(cases):
    rows=[deepcopy(x) for x in (cases or [])]
    rows.sort(key=lambda x:str(x.get("case_id","")))
    return {
        "cases":rows,
        "summary":{
            "total_cases":len(rows),
            "ready_cases":sum(1 for x in rows if str(x.get("readiness") or "").upper()=="READY_FOR_HUMAN_REVIEW"),
            "blocked_cases":sum(1 for x in rows if str(x.get("readiness") or "").upper()=="BLOCKED"),
            "degraded_cases":sum(1 for x in rows if str(x.get("readiness") or "").upper()=="DEGRADED"),
        },
        "auto_corrective_action_performed":False,
        "decision_reversal_performed":False,
        "execution_authority":"NONE",
    }
