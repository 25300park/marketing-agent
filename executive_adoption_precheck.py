PRECHECK_VERSION = "EXECUTIVE_ADOPTION_PRECHECK/v1"
REQUIRED = ("APPROVAL_PRESENT","ROLLBACK_READY","OWNER_ASSIGNED","VALIDATION_PLAN_READY","AUDIT_READY")

def run_adoption_precheck(checks):
    normalized={str(x).upper() for x in (checks or [])}
    missing=[x for x in REQUIRED if x not in normalized]
    return {"check_state":"PASS" if not missing else "FAIL","missing":missing}
