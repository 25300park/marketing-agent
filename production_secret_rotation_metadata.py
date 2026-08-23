from datetime import datetime
def _parse(v):
    if not v:return None
    return datetime.fromisoformat(str(v).replace("Z","+00:00"))
def evaluate_rotation_metadata(*,expires_at,rotation_due_at,now):
    exp=_parse(expires_at); due=_parse(rotation_due_at); cur=_parse(now)
    if not exp or not cur: state="UNKNOWN"
    elif cur>=exp: state="EXPIRED"
    elif due and cur>=due: state="EXPIRING"
    else: state="VALID"
    return {"credential_state":state,"expires_at":expires_at,"rotation_due_at":rotation_due_at,"auto_rotation_allowed":False}
