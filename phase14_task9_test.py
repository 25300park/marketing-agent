from production_security_publish_authorization_boundary import evaluate_human_publish_authorization_boundary
r=evaluate_human_publish_authorization_boundary(human_authorized=True,qa_pass=True,ceo_approved=True,publisher_ready=True,live_enabled=True)
assert r["publish_boundary_state"]=="AUTHORIZED"
r2=evaluate_human_publish_authorization_boundary(human_authorized=False,qa_pass=True,ceo_approved=True,publisher_ready=True,live_enabled=True)
assert r2["publish_boundary_state"]=="BLOCKED"
print("PHASE14_TASK_09_HUMAN_PUBLISH_BOUNDARY = PASS")