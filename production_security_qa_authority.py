def bind_qa_authority(*,role,permission,qa_gate_active):
    ok=str(role).upper()=="QA" and permission=="QA_DECIDE" and bool(qa_gate_active)
    return {"authority_state":"AUTHORIZED" if ok else "DENIED","ceo_authority_granted":False,"publisher_authority_granted":False}
