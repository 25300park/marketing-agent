from copy import deepcopy
class ExecutiveExecutionAuthorizationAPI:
    def __init__(self,read_model):
        self._records={str(x.get("authorization_id")):deepcopy(x) for x in (read_model or {}).get("authorizations",[]) if x.get("authorization_id")}
    def get_authorizations(self):
        return {"ok":True,"data":[deepcopy(v) for _,v in sorted(self._records.items())]}
    def get_summary(self):
        rows=list(self._records.values())
        return {"ok":True,"data":{"total_authorizations":len(rows),"authorized":sum(1 for x in rows if str(x.get("authorization_state") or "").upper()=="AUTHORIZED")}}
    def get_authorization(self,authorization_id):
        row=self._records.get(str(authorization_id))
        return {"ok":True,"data":deepcopy(row)} if row else {"ok":False,"error":{"code":"EXECUTION_AUTHORIZATION_NOT_FOUND"}}
    def record_human_execution_authorization(self,payload):
        d=deepcopy(payload or {})
        required=("authorization_id","preparation_id","preparation_state","authorization_state","authorization_origin","authorized_by_role","evidence_refs")
        if any(not d.get(k) for k in required):
            return {"ok":False,"error":{"code":"EXECUTION_AUTHORIZATION_REQUIRED_FIELD_MISSING"}}
        if str(d.get("preparation_state")).upper()!="READY":
            return {"ok":False,"error":{"code":"READY_PREPARATION_REQUIRED"}}
        if str(d.get("authorization_origin")).upper()!="HUMAN_MANUAL":
            return {"ok":False,"error":{"code":"HUMAN_AUTHORIZATION_ORIGIN_REQUIRED"}}
        aid=str(d["authorization_id"])
        if aid in self._records:
            return {"ok":False,"error":{"code":"AUTHORIZATION_RECORD_IMMUTABLE"}}
        record={**d,"authorization_id":aid,"preparation_state":"READY","authorization_state":str(d["authorization_state"]).upper(),"authorization_origin":"HUMAN_MANUAL","evidence_refs":sorted(set(d.get("evidence_refs",[]))),"immutable":True,"auto_authorization":False,"execution_performed":False}
        self._records[aid]=deepcopy(record)
        return {"ok":True,"data":deepcopy(record)}
