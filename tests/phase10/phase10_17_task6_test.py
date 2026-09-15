from src.orchestration.runtime_delivery_reconciliation_authorization_consistency import verify_authorization_scope_consistency
r=verify_authorization_scope_consistency(authorized_target="WORDPRESS",verified_target="WORDPRESS",authorized_channel="WEBSITE",verified_channel="WEBSITE",authorized_payload_fingerprint="pfp",verified_payload_fingerprint="pfp")
assert r["authorization_scope_consistent"] is True
print("P1017_TASK_06_AUTH_SCOPE = PASS")