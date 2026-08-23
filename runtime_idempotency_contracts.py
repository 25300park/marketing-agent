import json,hashlib
def build_runtime_idempotency_key(*,source_authorization_id,work_type,target_agent,parameters):
    raw={"source_authorization_id":source_authorization_id,"work_type":str(work_type).upper(),"target_agent":str(target_agent).upper(),"parameters":parameters}
    return hashlib.sha256(json.dumps(raw,sort_keys=True,separators=(",",":")).encode()).hexdigest()
