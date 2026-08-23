from executive_adoption_precheck import run_adoption_precheck
allc=["APPROVAL_PRESENT","ROLLBACK_READY","OWNER_ASSIGNED","VALIDATION_PLAN_READY","AUDIT_READY"]
assert run_adoption_precheck(allc)["check_state"]=="PASS"
assert run_adoption_precheck(["APPROVAL_PRESENT"])["check_state"]=="FAIL"
print("EI_893_PRECHECK_GATE_PASS = True")