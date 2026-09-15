def integrate_request_result(*,runtime_request_id,runtime_result_id,request_state,result_state):
    valid=bool(runtime_request_id) and bool(runtime_result_id)
    return {"runtime_request_id":runtime_request_id,"runtime_result_id":runtime_result_id,"request_state":str(request_state or "UNKNOWN").upper(),"result_state":str(result_state or "UNKNOWN").upper(),"integration_state":"VALID" if valid else "BLOCKED","read_only":True}
