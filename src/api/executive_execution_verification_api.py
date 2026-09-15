from copy import deepcopy
class ExecutiveExecutionVerificationAPI:
    def __init__(self,read_model):
        self._records={str(x.get("verification_id")):deepcopy(x) for x in (read_model or {}).get("verifications",[]) if x.get("verification_id")}
    def get_verifications(self):
        return {"ok":True,"data":[deepcopy(v) for _,v in sorted(self._records.items())]}
    def get_verification(self,verification_id):
        r=self._records.get(str(verification_id))
        return {"ok":True,"data":deepcopy(r)} if r else {"ok":False,"error":{"code":"EXECUTION_VERIFICATION_NOT_FOUND"}}
    def record_verification(self,payload):
        d=deepcopy(payload or {})
        required=("verification_id","execution_id","verification_state","evidence_refs")
        if any(not d.get(k) for k in required):
            return {"ok":False,"error":{"code":"EXECUTION_VERIFICATION_REQUIRED_FIELD_MISSING"}}
        vid=str(d["verification_id"])
        if vid in self._records:
            return {"ok":False,"error":{"code":"VERIFICATION_RECORD_IMMUTABLE"}}
        r={**d,"verification_id":vid,"verification_state":str(d["verification_state"]).upper(),"evidence_refs":sorted(set(d.get("evidence_refs",[]))),"immutable":True,"auto_retry_performed":False,"auto_rollback_performed":False,"auto_corrective_action_performed":False}
        self._records[vid]=deepcopy(r)
        return {"ok":True,"data":deepcopy(r)}
