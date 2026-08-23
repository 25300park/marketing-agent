def bind_dispatch_receipt(*,dispatch_id,dispatch_receipt_id,dispatch_state,immutable):
    state=str(dispatch_state or "").upper()
    valid=bool(dispatch_id) and bool(dispatch_receipt_id) and state in ("ACCEPTED","RUNNING","SUCCEEDED","FAILED","REJECTED","TIMED_OUT","CANCELLED") and bool(immutable)
    return {"dispatch_id":dispatch_id,"dispatch_receipt_id":dispatch_receipt_id,"dispatch_state":state,"binding_state":"VALID" if valid else "BLOCKED"}
