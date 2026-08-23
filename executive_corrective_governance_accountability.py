def build_corrective_accountability(*,record_id,owner_role,followup_due,followup_required):
    return {"record_id":str(record_id),"owner_role":str(owner_role),"followup_due":followup_due,"followup_required":bool(followup_required),"accountability_state":"ACTIVE" if owner_role else "UNKNOWN"}
