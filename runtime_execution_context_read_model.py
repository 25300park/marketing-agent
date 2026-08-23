from copy import deepcopy
def build_execution_context_read_model(rows):
    data=deepcopy(rows or [])
    return {"execution_contexts":data,"summary":{"total":len(data)},"mode":"READ_ONLY_EXECUTION_CONTEXT"}
