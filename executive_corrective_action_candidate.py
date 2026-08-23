CORRECTIVE_ACTION_VERSION = "EXECUTIVE_CORRECTIVE_ACTION_CANDIDATE/v1"

def generate_corrective_action_candidates(*, root_causes, followup_trigger):
    trigger=str(followup_trigger or "UNKNOWN").upper()
    if trigger=="NONE":
        return []
    options=[]
    for idx,item in enumerate(root_causes or [],1):
        options.append({
            "action_id":f"CA-{idx}",
            "basis":str(item.get("cause") or "UNKNOWN"),
            "state":"REVIEW_ONLY",
            "execution_authority":"NONE",
            "requires_human_approval":True,
        })
    if not options:
        options.append({
            "action_id":"CA-1",
            "basis":"GENERAL_REVIEW",
            "state":"REVIEW_ONLY",
            "execution_authority":"NONE",
            "requires_human_approval":True,
        })
    return options
