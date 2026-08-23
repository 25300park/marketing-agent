def resolve_delivery_outcome(*,execution_state,verification_state):
    e=str(execution_state or "UNKNOWN").upper(); v=str(verification_state or "UNKNOWN").upper()
    if e=="EXECUTED" and v=="VERIFIED": out="DELIVERED_AND_VERIFIED"
    elif e=="EXECUTED" and v=="MISMATCH": out="DELIVERED_WITH_MISMATCH"
    elif e in ("FAILED","BLOCKED") or v=="FAILED": out="DELIVERY_FAILED"
    else: out="DELIVERY_UNKNOWN"
    return {"delivery_outcome":out}
