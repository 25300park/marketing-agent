ALLOWED_CODES=("AGENT_EXECUTION_FAILED","OUTPUT_VALIDATION_FAILED","OUTPUT_INCOMPLETE","RESULT_INTEGRITY_MISMATCH","EXECUTION_TIMEOUT","AGENT_REJECTED","PROVIDER_ERROR","CONTEXT_MISMATCH")
def build_result_failure(*,code,reason):
    c=str(code or "").upper()
    return {"code":c if c in ALLOWED_CODES else "AGENT_EXECUTION_FAILED","reason":str(reason),"immutable":True}
