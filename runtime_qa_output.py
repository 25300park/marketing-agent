def intake_qa_output(output):
    o=dict(output or {})
    valid=str(o.get("state") or "").upper() in ("PASS","FAIL","BLOCKED") and "score" in o
    return {"output":o,"intake_state":"VALID" if valid else "BLOCKED"}
