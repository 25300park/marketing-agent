from copy import deepcopy
class ExecutiveRecoveryPreparationAPI:
    def __init__(self,read_model):
        self._records={str(x.get("preparation_id")):deepcopy(x) for x in (read_model or {}).get("preparations",[]) if x.get("preparation_id")}
    def get_preparations(self):
        return {"ok":True,"data":[deepcopy(v) for _,v in sorted(self._records.items())]}
    def get_preparation(self,preparation_id):
        row=self._records.get(str(preparation_id))
        return {"ok":True,"data":deepcopy(row)} if row else {"ok":False,"error":{"code":"RECOVERY_PREPARATION_NOT_FOUND"}}
    def create_recovery_preparation(self,payload):
        d=deepcopy(payload or {})
        req=("preparation_id","authorization_id","authorization_state","recovery_type","target","parameters","evidence_refs")
        if any(not d.get(k) for k in req): return {"ok":False,"error":{"code":"RECOVERY_PREPARATION_REQUIRED_FIELD_MISSING"}}
        if str(d.get("authorization_state")).upper()!="AUTHORIZED":
            return {"ok":False,"error":{"code":"AUTHORIZED_RECOVERY_REQUIRED"}}
        pid=str(d["preparation_id"])
        if pid in self._records: return {"ok":False,"error":{"code":"RECOVERY_PREPARATION_IMMUTABLE"}}
        r={**d,"preparation_id":pid,"authorization_state":"AUTHORIZED","recovery_type":str(d["recovery_type"]).upper(),"preparation_state":str(d.get("preparation_state","DRAFT")).upper(),"evidence_refs":sorted(set(d.get("evidence_refs",[]))),"immutable":True,"recovery_executed":False}
        self._records[pid]=deepcopy(r); return {"ok":True,"data":deepcopy(r)}
