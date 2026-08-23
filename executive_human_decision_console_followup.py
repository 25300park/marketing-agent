def build_followup_view(*,review_date,followup_required,owner_role):
    return {"review_date":review_date,"followup_required":bool(followup_required),"owner_role":str(owner_role),"execution_authority":"NONE"}
