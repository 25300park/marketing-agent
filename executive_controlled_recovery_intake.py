def build_authorized_recovery_intake(*,authorization_id,authorization_state,preparation_id,preparation_state,recovery_type):
    valid=str(authorization_state).upper()=="AUTHORIZED" and str(preparation_state).upper()=="READY" and str(recovery_type).upper() in ("RETRY","ROLLBACK")
    return {"authorization_id":str(authorization_id),"preparation_id":str(preparation_id),"authorization_state":str(authorization_state).upper(),"preparation_state":str(preparation_state).upper(),"recovery_type":str(recovery_type).upper(),"intake_state":"VALID" if valid else "BLOCKED"}
