def build_preparation_packet_intake(*,preparation_id,preparation_state,immutable,source_ref):
    state=str(preparation_state or "UNKNOWN").upper()
    valid=state=="READY" and bool(immutable)
    return {"preparation_id":str(preparation_id),"preparation_state":state,"immutable":bool(immutable),"source_ref":str(source_ref),"intake_state":"VALID" if valid else "BLOCKED","execution_performed":False}
