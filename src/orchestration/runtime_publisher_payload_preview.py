from copy import deepcopy
def bind_publish_payload_preview(payload):
    p=deepcopy(payload or {})
    valid=isinstance(p,dict) and bool(p)
    return {"publish_payload_preview":p,"payload_preview_valid":valid,"preview_only":True,"external_delivery_allowed":False,"immutable":True}
