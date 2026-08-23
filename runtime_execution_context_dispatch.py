def bind_dispatch(*,dispatch_id,dispatch_receipt_id,dispatch_state):
    valid=bool(dispatch_id) and bool(dispatch_receipt_id) and str(dispatch_state or "").upper() in ("ACCEPTED","RUNNING")
    return {"dispatch_id":dispatch_id,"dispatch_receipt_id":dispatch_receipt_id,"dispatch_state":str(dispatch_state or "").upper(),"binding_state":"VALID" if valid else "BLOCKED"}
