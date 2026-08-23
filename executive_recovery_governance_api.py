from copy import deepcopy
class ExecutiveRecoveryGovernanceAPI:
    def __init__(self,read_model):
        self._records={str(x.get("case_id")):deepcopy(x) for x in (read_model or {}).get("cases",[]) if x.get("case_id")}
    def get_cases(self): return {"ok":True,"data":[deepcopy(v) for _,v in sorted(self._records.items())]}
    def get_case(self,case_id):
        r=self._records.get(str(case_id)); return {"ok":True,"data":deepcopy(r)} if r else {"ok":False,"error":{"code":"RECOVERY_CASE_NOT_FOUND"}}
    def create_recovery_case(self,payload):
        d=deepcopy(payload or {}); req=("case_id","execution_id","verification_id","exception_type","severity","evidence_refs")
        if any(not d.get(k) for k in req): return {"ok":False,"error":{"code":"RECOVERY_CASE_REQUIRED_FIELD_MISSING"}}
        cid=str(d["case_id"])
        if cid in self._records: return {"ok":False,"error":{"code":"RECOVERY_RECORD_IMMUTABLE"}}
        r={**d,"case_id":cid,"case_state":str(d.get("case_state","UNDER_REVIEW")).upper(),"evidence_refs":sorted(set(d.get("evidence_refs",[]))),"immutable":True,"auto_retry_performed":False,"auto_rollback_performed":False,"auto_recovery_performed":False}
        self._records[cid]=deepcopy(r); return {"ok":True,"data":deepcopy(r)}
