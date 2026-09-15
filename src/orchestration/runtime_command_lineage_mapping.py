def map_command_lineage(*,command_id,authorization_id,evidence_refs):
    valid=bool(command_id) and bool(authorization_id)
    return {"command_id":command_id,"authorization_id":authorization_id,"evidence_refs":sorted(set(evidence_refs or [])),"lineage_state":"VALID" if valid else "BLOCKED"}
