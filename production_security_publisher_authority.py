def bind_publisher_authority(*,role,permission,publisher_gate_active):
    ok=str(role).upper()=="PUBLISHER" and permission=="PUBLISH_GATE" and bool(publisher_gate_active)
    return {"authority_state":"AUTHORIZED" if ok else "DENIED","human_authorization_bypass":False}
