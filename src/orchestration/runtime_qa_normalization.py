from copy import deepcopy
def normalize_qa_result(output):
    o=deepcopy(output or {})
    state=str(o.get("state") or "UNKNOWN").upper()
    valid=state in ("PASS","FAIL","BLOCKED")
    return {"normalized":valid,"qa_state":state,"score":o.get("score"),"findings":list(o.get("findings") or []),"blocking_findings":list(o.get("blocking_findings") or []),"warnings":list(o.get("warnings") or []),"evidence_refs":sorted(set(o.get("evidence_refs") or []))}
