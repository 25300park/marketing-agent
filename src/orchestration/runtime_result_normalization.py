from copy import deepcopy
from src.foundations.runtime_result_capture_contracts import ALLOWED_OUTPUT_TYPES
def normalize_agent_output(output):
    o=deepcopy(output or {})
    typ=str(o.get("type") or "").lower()
    if typ not in set(ALLOWED_OUTPUT_TYPES):
        return {"normalized":False,"output_type":typ,"output_payload":None,"validation_error":"OUTPUT_TYPE_NOT_ALLOWED"}
    return {"normalized":True,"output_type":typ,"output_payload":{"type":typ,"content":deepcopy(o.get("content"))}}
