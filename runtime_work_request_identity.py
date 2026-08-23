import hashlib
def build_runtime_request_id(*,source_authorization_id,source_task_mapping_id):
    raw=f"{source_authorization_id}|{source_task_mapping_id}".encode()
    return "rr_"+hashlib.sha256(raw).hexdigest()[:24]
