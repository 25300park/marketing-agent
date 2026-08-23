from copy import deepcopy
def intake_publish_payload_preview(payload,*,preview_only,external_delivery_allowed):
    p=deepcopy(payload or {})
    valid=isinstance(p,dict) and bool(p) and preview_only is True and external_delivery_allowed is False
    return {"payload":p,"preview_only":True,"external_delivery_allowed":False,"intake_state":"VALID" if valid else "BLOCKED"}
