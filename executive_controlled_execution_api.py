from copy import deepcopy
from executive_controlled_execution_authorization import recheck_authorization_validity
from executive_controlled_execution_allowlist import validate_execution_action
from executive_controlled_execution_target_lock import validate_target_lock
from executive_controlled_execution_parameter_integrity import validate_parameter_integrity
from executive_controlled_execution_preconditions import recheck_execution_preconditions
from executive_controlled_execution_dependencies import recheck_execution_dependencies
from executive_controlled_execution_idempotency import build_execution_key, ExecutionIdempotencyGuard
from executive_controlled_execution_result import build_execution_result

class ExecutiveControlledExecutionAPI:
    def __init__(self,registry):
        self._registry=registry; self._guard=ExecutionIdempotencyGuard(); self._records={}
    def get_executions(self): return {"ok":True,"data":[deepcopy(v) for _,v in sorted(self._records.items())]}
    def get_execution(self,execution_id):
        r=self._records.get(str(execution_id))
        return {"ok":True,"data":deepcopy(r)} if r else {"ok":False,"error":{"code":"EXECUTION_NOT_FOUND"}}
    def execute_authorized(self,payload):
        d=deepcopy(payload or {})
        if str(d.get("preparation_state")).upper()!="READY":
            return {"ok":False,"error":{"code":"READY_PREPARATION_REQUIRED"}}
        ar=recheck_authorization_validity(authorization_state=d.get("authorization_state"),expired=d.get("authorization_expired"),superseded=d.get("authorization_superseded"),revoked=d.get("authorization_revoked"))
        if not ar["authorization_valid"]: return {"ok":False,"error":{"code":"AUTHORIZATION_INVALID"}}
        if not validate_execution_action(d.get("action_type"))["allowed"]: return {"ok":False,"error":{"code":"ACTION_NOT_ALLOWED"}}
        if not validate_target_lock(prepared_target=d.get("prepared_target"),authorized_target=d.get("authorized_target"),requested_target=d.get("requested_target"))["target_lock_valid"]:
            return {"ok":False,"error":{"code":"TARGET_LOCK_MISMATCH"}}
        if not validate_parameter_integrity(prepared_parameters=d.get("prepared_parameters"),authorized_parameters=d.get("authorized_parameters"),requested_parameters=d.get("requested_parameters"))["parameter_integrity_valid"]:
            return {"ok":False,"error":{"code":"PARAMETER_INTEGRITY_MISMATCH"}}
        if not recheck_execution_preconditions(d.get("preconditions"))["preconditions_valid"]:
            return {"ok":False,"error":{"code":"PRECONDITION_RECHECK_FAILED"}}
        if not recheck_execution_dependencies(d.get("dependencies"))["dependencies_valid"]:
            return {"ok":False,"error":{"code":"DEPENDENCY_RECHECK_FAILED"}}
        key=build_execution_key(authorization_id=d.get("authorization_id"),preparation_id=d.get("preparation_id"),action_type=d.get("action_type"),target_id=(d.get("requested_target") or {}).get("id"),parameters=d.get("requested_parameters"))
        if not self._guard.claim(key,"RUNNING"): return {"ok":False,"error":{"code":"DUPLICATE_EXECUTION_BLOCKED"}}
        out=self._registry.execute(d.get("action_type"),d.get("requested_target"),d.get("requested_parameters"),{"authorization_id":d.get("authorization_id"),"preparation_id":d.get("preparation_id")})
        state=str(out.get("status","FAILED")).upper()
        self._guard.update(key,state)
        result=build_execution_result(execution_id=d.get("execution_id"),preparation_id=d.get("preparation_id"),authorization_id=d.get("authorization_id"),action_type=d.get("action_type"),target=d.get("requested_target"),started_at=d.get("started_at"),completed_at=d.get("completed_at"),execution_state=state,requested_parameters=d.get("requested_parameters"),applied_parameters=out.get("applied_parameters"),result_summary=out.get("result_summary",""),failure_code=out.get("failure_code"),failure_reason=out.get("failure_reason"),evidence_refs=d.get("evidence_refs",[]),rollback_required=state=="PARTIAL",rollback_reason="PARTIAL_EXECUTION" if state=="PARTIAL" else None)
        self._records[str(d.get("execution_id"))]=deepcopy(result)
        return {"ok":state=="SUCCEEDED","data":deepcopy(result)}
