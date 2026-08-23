from copy import deepcopy
from executive_controlled_recovery_authorization import recheck_recovery_authorization
from executive_controlled_recovery_allowlist import validate_recovery_type
from executive_controlled_recovery_target_lock import validate_recovery_execution_target_lock
from executive_controlled_recovery_parameter_integrity import validate_recovery_parameter_integrity
from executive_controlled_recovery_preconditions import recheck_recovery_preconditions
from executive_controlled_recovery_dependencies import recheck_recovery_dependencies
from executive_controlled_recovery_idempotency import build_recovery_execution_key, RecoveryIdempotencyGuard
from executive_controlled_recovery_result import build_recovery_execution_result
from executive_controlled_recovery_retry_verification import verify_retry_result
from executive_controlled_recovery_rollback_verification import verify_rollback_result

class ExecutiveControlledRecoveryAPI:
    def __init__(self,registry):
        self._registry=registry; self._guard=RecoveryIdempotencyGuard(); self._records={}
    def get_recoveries(self):
        return {"ok":True,"data":[deepcopy(v) for _,v in sorted(self._records.items())]}
    def get_recovery(self,recovery_execution_id):
        r=self._records.get(str(recovery_execution_id))
        return {"ok":True,"data":deepcopy(r)} if r else {"ok":False,"error":{"code":"RECOVERY_EXECUTION_NOT_FOUND"}}
    def execute_authorized_recovery(self,payload):
        d=deepcopy(payload or {})
        if str(d.get("preparation_state")).upper()!="READY" or d.get("preparation_stale") or d.get("preparation_superseded"):
            return {"ok":False,"error":{"code":"RECOVERY_PREPARATION_INVALID"}}
        ar=recheck_recovery_authorization(authorization_state=d.get("authorization_state"),expired=d.get("authorization_expired"),superseded=d.get("authorization_superseded"),revoked=d.get("authorization_revoked"))
        if not ar["authorization_valid"]: return {"ok":False,"error":{"code":"RECOVERY_AUTHORIZATION_INVALID"}}
        if not validate_recovery_type(d.get("recovery_type"))["allowed"]: return {"ok":False,"error":{"code":"RECOVERY_TYPE_NOT_ALLOWED"}}
        if not validate_recovery_execution_target_lock(authorized_target=d.get("authorized_target"),prepared_target=d.get("prepared_target"),requested_target=d.get("requested_target"))["target_lock_valid"]:
            return {"ok":False,"error":{"code":"RECOVERY_TARGET_LOCK_MISMATCH"}}
        if not validate_recovery_parameter_integrity(authorized_parameters=d.get("authorized_parameters"),prepared_parameters=d.get("prepared_parameters"),requested_parameters=d.get("requested_parameters"))["parameter_integrity_valid"]:
            return {"ok":False,"error":{"code":"RECOVERY_PARAMETER_INTEGRITY_MISMATCH"}}
        if not recheck_recovery_preconditions(d.get("preconditions"))["preconditions_valid"]:
            return {"ok":False,"error":{"code":"RECOVERY_PRECONDITION_RECHECK_FAILED"}}
        if not recheck_recovery_dependencies(d.get("dependencies"))["dependencies_valid"]:
            return {"ok":False,"error":{"code":"RECOVERY_DEPENDENCY_RECHECK_FAILED"}}
        key=build_recovery_execution_key(authorization_id=d.get("authorization_id"),preparation_id=d.get("preparation_id"),recovery_type=d.get("recovery_type"),target_id=(d.get("requested_target") or {}).get("id"),parameters=d.get("requested_parameters"))
        if not self._guard.claim(key,"RUNNING"): return {"ok":False,"error":{"code":"DUPLICATE_RECOVERY_BLOCKED"}}
        out=self._registry.execute(d.get("recovery_type"),d.get("requested_target"),d.get("requested_parameters"),{"authorization_id":d.get("authorization_id"),"preparation_id":d.get("preparation_id")})
        state=str(out.get("status","FAILED")).upper()
        observed=deepcopy(out.get("observed_outcome") or {})
        expected=deepcopy(d.get("expected_recovery_outcome") or {})
        if str(d.get("recovery_type")).upper()=="ROLLBACK":
            v=verify_rollback_result(expected_restored_state=expected,observed_state=observed)
        else:
            v=verify_retry_result(expected=expected,observed=observed)
        if v["verification_state"]=="RECOVERY_RESULT_MISMATCH" and state=="SUCCEEDED":
            state="MANUAL_REVIEW_REQUIRED"
        self._guard.update(key,state)
        result=build_recovery_execution_result(recovery_execution_id=d.get("recovery_execution_id"),authorization_id=d.get("authorization_id"),preparation_id=d.get("preparation_id"),case_id=d.get("case_id"),original_execution_id=d.get("original_execution_id"),recovery_type=d.get("recovery_type"),target=d.get("requested_target"),started_at=d.get("started_at"),completed_at=d.get("completed_at"),recovery_state=state,requested_parameters=d.get("requested_parameters"),applied_parameters=out.get("applied_parameters"),expected_recovery_outcome=expected,observed_recovery_outcome=observed,result_summary=out.get("result_summary",""),failure_code=out.get("failure_code"),failure_reason=out.get("failure_reason"),evidence_refs=d.get("evidence_refs",[]),human_review_required=state in ("FAILED","PARTIAL","MANUAL_REVIEW_REQUIRED"))
        result["verification_state"]=v["verification_state"]
        self._records[str(d.get("recovery_execution_id"))]=deepcopy(result)
        return {"ok":state=="SUCCEEDED","data":deepcopy(result)}
