def build_human_decision_rationale_view(*,summary,reason_codes):
    return {"summary":str(summary),"reason_codes":sorted(set(str(x).upper() for x in (reason_codes or []))),"read_only":True}
