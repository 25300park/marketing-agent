from production_secret_availability import validate_credential_availability
r=validate_credential_availability(credential_ref="wp-prod",required=True,reference_exists=True,resolver_available=True,secret_available=True)
assert r["availability_state"]=="VALID"
print("PHASE13_TASK_08_AVAILABILITY = PASS")