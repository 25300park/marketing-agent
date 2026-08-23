def confirm_authorized_target(*,target_type,target_id,confirmed):
    return {"target_type":str(target_type).upper(),"target_id":str(target_id),"target_confirmed":bool(confirmed and target_id),"execution_performed":False}
