from copy import deepcopy
def build_dispatch_payload(**kwargs):
    r=deepcopy(kwargs)
    r["evidence_refs"]=sorted(set(r.get("evidence_refs",[]) or []))
    r["mock_only"]=True
    r["external_delivery_allowed"]=False
    r["payload_override_allowed"]=False
    return r
