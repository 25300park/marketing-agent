import json,hashlib
def build_work_request_idempotency_key(*,source_authorization_id,source_task_mapping_id,work_type,target_agent,parameters,constraints):
    raw={"source_authorization_id":source_authorization_id,"source_task_mapping_id":source_task_mapping_id,"work_type":str(work_type).upper(),"target_agent":str(target_agent).upper(),"parameters":parameters,"constraints":constraints}
    return hashlib.sha256(json.dumps(raw,sort_keys=True,separators=(",",":")).encode()).hexdigest()
