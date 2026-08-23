CONFLICT_VERSION = "EXECUTIVE_POLICY_CONFLICT_ANALYSIS/v1"

def analyze_policy_conflict(*, current_policy, proposed_policy):
    current = dict(current_policy or {})
    proposed = dict(proposed_policy or {})
    conflicts=[]
    for key in sorted(set(current) & set(proposed)):
        if current[key] != proposed[key]:
            conflicts.append({"field":key,"current":current[key],"proposed":proposed[key]})
    return {"conflict_count":len(conflicts),"conflicts":conflicts,"status":"CONFLICT" if conflicts else "NONE"}
