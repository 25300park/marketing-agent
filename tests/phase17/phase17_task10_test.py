from production_acceptance_human_authorization import evaluate_human_publish_authorization_scenario
r=evaluate_human_publish_authorization_scenario(authorization_id="ha1",human_authorized=True,qa_pass=True,ceo_approved=True,publisher_ready=True)
assert r["acceptance_state"]=="PASS" and r["publish_allowed"] is True
r2=evaluate_human_publish_authorization_scenario(authorization_id="ha2",human_authorized=False,qa_pass=True,ceo_approved=True,publisher_ready=True)
assert r2["acceptance_state"]=="PASS" and r2["publish_allowed"] is False
print("PHASE17_TASK_10_HUMAN_AUTH = PASS")