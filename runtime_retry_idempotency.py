def revalidate_retry_idempotency(*,original_idempotency_key,previous_dispatch_id,previous_runtime_result_id,next_attempt_number):
    valid=all((original_idempotency_key,previous_dispatch_id,previous_runtime_result_id)) and isinstance(next_attempt_number,int) and next_attempt_number>0
    return {"original_idempotency_key":original_idempotency_key,"previous_dispatch_id":previous_dispatch_id,"previous_runtime_result_id":previous_runtime_result_id,"next_attempt_number":next_attempt_number,"idempotency_valid":bool(valid),"bypass_allowed":False}
