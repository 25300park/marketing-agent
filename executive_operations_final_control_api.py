from copy import deepcopy
class ExecutiveOperationsFinalControlAPI:
    def __init__(self,read_model):
        self._records={str(x.get("record_id")):deepcopy(x) for x in (read_model or {}).get("records",[]) if x.get("record_id")}
    def get_records(self):
        return {"ok":True,"data":[deepcopy(v) for _,v in sorted(self._records.items())]}
    def get_record(self,record_id):
        r=self._records.get(str(record_id))
        return {"ok":True,"data":deepcopy(r)} if r else {"ok":False,"error":{"code":"PHASE9_FINAL_RECORD_NOT_FOUND"}}
    def record_final_assessment(self,payload):
        d=deepcopy(payload or {})
        req=("record_id","readiness_state","phase9_complete","evidence_refs")
        if any(d.get(k) in (None,"") for k in req):
            return {"ok":False,"error":{"code":"PHASE9_FINAL_REQUIRED_FIELD_MISSING"}}
        rid=str(d["record_id"])
        if rid in self._records:
            return {"ok":False,"error":{"code":"PHASE9_FINAL_RECORD_IMMUTABLE"}}
        r={**d,"record_id":rid,"readiness_state":str(d["readiness_state"]).upper(),"evidence_refs":sorted(set(d.get("evidence_refs",[]))),"immutable":True,"new_operational_authority":False,"operational_write_authority":False}
        self._records[rid]=deepcopy(r)
        return {"ok":True,"data":deepcopy(r)}
