import hashlib
def build_publish_idempotency_key(*,source_runtime_result_id,publisher_gate_record_id,target,channel,payload_fingerprint):
    raw="|".join([str(source_runtime_result_id),str(publisher_gate_record_id),str(target).upper(),str(channel).upper(),str(payload_fingerprint)])
    return {"publish_idempotency_key":hashlib.sha256(raw.encode()).hexdigest(),"idempotency_prepared":True}
