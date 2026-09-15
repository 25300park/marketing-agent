from src.api.production_security_api_authorization import evaluate_api_authorization
r=evaluate_api_authorization(identity="u1",role="CEO",permission="CEO_APPROVE",environment="production",resource_scope="CAMPAIGN",allowed_scope="CAMPAIGN",lifecycle_allows=True,rbac_authorized=True)
assert r["authorization_state"]=="AUTHORIZED"
print("PHASE14_TASK_04_API_AUTH = PASS")