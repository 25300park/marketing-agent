from copy import deepcopy
def build_runtime_operations_console(runtime_record):
    r=deepcopy(runtime_record or {})
    lineage_keys=("runtime_request_id","dispatch_record_id","execution_context_id","runtime_result_id")
    visible=all(bool(r.get(k)) for k in lineage_keys)
    return {"console_state":"READY","runtime":r,"lineage_visible":visible,"direct_state_mutation_allowed":False}
