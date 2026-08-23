ALTERNATIVE_OUTCOME_VERSION = "EXECUTIVE_DECISION_ALTERNATIVE_OUTCOMES/v1"

def classify_alternatives(*, selected_option_id, alternatives):
    ids=sorted(set(str(x.get("option_id")) for x in (alternatives or []) if x.get("option_id") is not None))
    selected=[] if selected_option_id is None else [str(selected_option_id)] if str(selected_option_id) in ids else []
    rejected=[x for x in ids if x not in selected]
    return {"selected":selected,"rejected":rejected}
