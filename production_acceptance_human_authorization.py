def evaluate_human_publish_authorization_scenario(*,authorization_id,human_authorized,qa_pass,ceo_approved,publisher_ready):
    valid=bool(authorization_id and qa_pass and ceo_approved and publisher_ready)
    return {"acceptance_state":"PASS" if valid else "FAIL","authorization_state":"AUTHORIZED" if human_authorized and valid else "BLOCKED","publish_allowed":bool(human_authorized and valid)}
