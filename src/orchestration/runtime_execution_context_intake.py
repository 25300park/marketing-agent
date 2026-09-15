def intake_dispatch_receipt(receipt):
    r=dict(receipt or {})
    valid=bool(r.get("dispatch_receipt_id")) and bool(r.get("dispatch_id")) and str(r.get("dispatch_state","")).upper() in ("ACCEPTED","RUNNING") and bool(r.get("immutable"))
    return {"dispatch_receipt_id":r.get("dispatch_receipt_id"),"dispatch_id":r.get("dispatch_id"),"intake_state":"VALID" if valid else "BLOCKED"}
