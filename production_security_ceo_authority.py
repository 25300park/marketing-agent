def bind_ceo_authority(*,role,permission,ceo_gate_active):
    ok=str(role).upper()=="CEO" and permission=="CEO_APPROVE" and bool(ceo_gate_active)
    return {"authority_state":"AUTHORIZED" if ok else "DENIED","publisher_execution_granted":False,"qa_authority_granted":False}
