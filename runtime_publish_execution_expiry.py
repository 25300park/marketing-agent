from datetime import datetime
def _parse(v): return datetime.fromisoformat(str(v).replace("Z","+00:00"))
def recheck_authorization_freshness(*,executed_at,expires_at):
    fresh=_parse(executed_at) < _parse(expires_at)
    return {"authorization_fresh":fresh,"authorization_state":"AUTHORIZED" if fresh else "EXPIRED"}
