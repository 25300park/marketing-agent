def build_execution_authorization_accountability(*,authorization_id,authorized_by_role,accountability_owner,valid_until):
    return {"authorization_id":str(authorization_id),"authorized_by_role":str(authorized_by_role),"accountability_owner":str(accountability_owner),"valid_until":valid_until,"accountability_state":"ACTIVE" if accountability_owner else "UNKNOWN","execution_performed":False}
