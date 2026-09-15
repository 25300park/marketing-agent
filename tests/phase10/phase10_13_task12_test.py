from src.orchestration.runtime_publish_preparation_credentials import check_credential_reference
assert check_credential_reference(credential_ref="cred1")["credential_ref_present"] is True
assert "credential_secret" not in check_credential_reference(credential_ref="cred1")
print("P1013_TASK_12_CREDENTIAL_REF = PASS")