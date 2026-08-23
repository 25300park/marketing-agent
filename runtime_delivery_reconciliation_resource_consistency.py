def verify_external_resource_consistency(*,execution_resource_id,verification_resource_id,resource_valid):
    valid=bool(resource_valid) and bool(execution_resource_id) and str(execution_resource_id)==str(verification_resource_id)
    return {"external_resource_consistent":valid,"retargeting_allowed":False}
