def evaluate_ceo_command_intake(*,command_id,identity,role,authorized,payload_valid):
    ok=all((command_id,identity,str(role).upper()=="CEO",authorized,payload_valid))
    return {"acceptance_state":"PASS" if ok else "FAIL","command_state":"REQUEST_ACCEPTED" if ok else "BLOCKED"}
