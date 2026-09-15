from copy import deepcopy
class ExecutiveRecoveryAuthorizationAPI:
    def __init__(self,read_model):
        self._records={str(x.get("authorization_id")):deepcopy(x) for x in (read_model or {}).get("authorizations",[]) if x.get("authorization_id")}
    def get_authorizations(self):
        return {"ok":True,"data":[deepcopy(v) for _,v in sorted(self._records.items())]}
    def get_authorization(self,authorization_id):
        row=self._records.get(str(authorization_id))
        return {"ok":True,"data":deepcopy(row)} if row else {"ok":False,"error":{"code":"RECOVERY_AUTHORIZATION_NOT_FOUND"}}
    def record_human_recovery_authorization(self,payload):
        d=deepcopy(payload or {})
        req=("authorization_id","case_id","execution_id","verification_id","selected_path","authorization_origin","authorized_by_role","authorization_state","evidence_refs")
        if any(not d.get(k) for k in req): return {"ok":False,"error":{"code":"RECOVERY_AUTHORIZATION_REQUIRED_FIELD_MISSING"}}
        if str(d.get("authorization_origin")).upper()!="HUMAN_MANUAL":
            return {"ok":False,"error":{"code":"HUMAN_RECOVERY_AUTHORIZATION_REQUIRED"}}
        aid=str(d["authorization_id"])
        if aid in self._records: return {"ok":False,"error":{"code":"RECOVERY_AUTHORIZATION_IMMUTABLE"}}
        r={**d,"authorization_id":aid,"selected_path":str(d["selected_path"]).upper(),"authorization_origin":"HUMAN_MANUAL","authorization_state":str(d["authorization_state"]).upper(),"evidence_refs":sorted(set(d.get("evidence_refs",[]))),"immutable":True,"recovery_executed":False}
        self._records[aid]=deepcopy(r); return {"ok":True,"data":deepcopy(r)}
