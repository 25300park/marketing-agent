def build_authorized_command_intake(*,command_id,authorization_id,authorization_state,command_type):
    valid=bool(command_id) and bool(authorization_id) and str(authorization_state).upper()=="AUTHORIZED"
    return {"command_id":str(command_id),"authorization_id":str(authorization_id),"command_type":str(command_type).upper(),"intake_state":"VALID" if valid else "BLOCKED"}
