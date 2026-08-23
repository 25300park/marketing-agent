from datetime import datetime,timedelta
def build_authorization_validity(*,authorized_at,authorization_valid_for_seconds):
    dt=datetime.fromisoformat(str(authorized_at).replace("Z","+00:00"))
    exp=dt+timedelta(seconds=int(authorization_valid_for_seconds))
    return {"authorized_at":dt.isoformat(),"expires_at":exp.isoformat(),"authorization_valid_for_seconds":int(authorization_valid_for_seconds)}
