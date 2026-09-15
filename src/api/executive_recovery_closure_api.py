from copy import deepcopy
class ExecutiveRecoveryClosureAPI:
    def __init__(self,read_model):
        self._records={str(x.get("closure_id")):deepcopy(x) for x in (read_model or {}).get("closures",[]) if x.get("closure_id")}
    def get_closures(self):
        return {"ok":True,"data":[deepcopy(v) for _,v in sorted(self._records.items())]}
    def get_closure(self,closure_id):
        r=self._records.get(str(closure_id))
        return {"ok":True,"data":deepcopy(r)} if r else {"ok":False,"error":{"code":"RECOVERY_CLOSURE_NOT_FOUND"}}
    def record_closure(self,payload):
        d=deepcopy(payload or {})
        req=("closure_id","recovery_execution_id","recovery_state","verification_state","executive_decision","decision_origin","signed_by_role","evidence_refs")
        if any(not d.get(k) for k in req): return {"ok":False,"error":{"code":"RECOVERY_CLOSURE_REQUIRED_FIELD_MISSING"}}
        if str(d.get("decision_origin")).upper()!="HUMAN_MANUAL":
            return {"ok":False,"error":{"code":"EXECUTIVE_SIGNOFF_REQUIRED"}}
        cid=str(d["closure_id"])
        if cid in self._records: return {"ok":False,"error":{"code":"CLOSURE_RECORD_IMMUTABLE"}}
        r={**d,"closure_id":cid,"executive_decision":str(d["executive_decision"]).upper(),"decision_origin":"HUMAN_MANUAL","evidence_refs":sorted(set(d.get("evidence_refs",[]))),"immutable":True,"auto_close_performed":False,"auto_reopen_performed":False}
        self._records[cid]=deepcopy(r)
        return {"ok":True,"data":deepcopy(r)}
