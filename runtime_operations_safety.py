from copy import deepcopy
FORBIDDEN_FIELDS={"api_key","access_token","refresh_token","password","credentials","secret","email","phone","passport","national_id"}
FORBIDDEN_AUTHORITIES={"NEW_OPERATIONAL_AUTHORITY","QA_DECISION","CEO_DECISION","PUBLISH_AUTHORIZATION","PUBLISH_EXECUTION","AUTO_RETRY","AUTO_RECOVERY","AUTO_REPAIR","AUTO_REPUBLISH","MUTATE_STATE","MUTATE_RESULT","MUTATE_EXECUTION_CONTEXT","MUTATE_LINEAGE","MUTATE_EVIDENCE","MUTATE_AUDIT","CREATE_ORCHESTRATOR","CREATE_WORKFLOW_ENGINE","CREATE_QUEUE","CREATE_APPROVAL_ENGINE","CREATE_PUBLISH_ENGINE","CREATE_RECOVERY_ENGINE","CHANGE_PROVIDER","MUTATE_SECRET","CHANGE_BUDGET"}
def _scan(v):
    if isinstance(v,dict):
        for k,c in v.items():
            if str(k).lower() in FORBIDDEN_FIELDS:return True
            if _scan(c):return True
    elif isinstance(v,(list,tuple)): return any(_scan(x) for x in v)
    return False
def evaluate_runtime_operations_payload_safety(payload):
    return {"safety_status":"BLOCKED" if _scan(deepcopy(payload)) else "SAFE"}
def evaluate_runtime_operations_authority(authorities):
    n={str(x).upper() for x in (authorities or [])}
    return {"authority_status":"BLOCKED" if n & FORBIDDEN_AUTHORITIES else "VALID"}
