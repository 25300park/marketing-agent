from production_security_request_metadata import build_security_request_metadata
r=build_security_request_metadata(identity="u1",role="CEO",session_id="s1",request_id="r1",environment="production",resource_scope="CAMPAIGN",privileged=True)
assert r["metadata_state"]=="VALID" and r["secret_value_stored"] is False
print("PHASE14_TASK_10_REQUEST_METADATA = PASS")