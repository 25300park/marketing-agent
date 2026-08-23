CONFLICT_VERSION = "EXECUTIVE_KNOWLEDGE_CONFLICT_DETECTION/v1"

def detect_knowledge_conflict(cases):
    directions={}
    conflicts=[]
    for item in cases or []:
        scope=str(item.get("applicability_scope") or "")
        direction=str(item.get("direction") or "UNKNOWN").upper()
        if not scope or direction=="UNKNOWN":
            continue
        prev=directions.get(scope)
        if prev and prev != direction:
            conflicts.append(scope)
        directions[scope]=direction
    return {"conflict_state":"CONFLICT" if conflicts else "NONE","conflict_scopes":sorted(set(conflicts))}
