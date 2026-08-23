from copy import deepcopy
class ExecutiveExecutionPreparationAPI:
    def __init__(self,read_model):
        self._records={str(x.get("preparation_id")):deepcopy(x) for x in (read_model or {}).get("packets",[]) if x.get("preparation_id")}
    def get_preparations(self):
        return {"ok":True,"data":[deepcopy(v) for _,v in sorted(self._records.items())]}
    def get_summary(self):
        rows=list(self._records.values())
        return {"ok":True,"data":{"total_packets":len(rows),"ready_packets":sum(1 for x in rows if str(x.get("state") or "").upper()=="READY")}}
    def get_preparation(self,preparation_id):
        r=self._records.get(str(preparation_id))
        return {"ok":True,"data":deepcopy(r)} if r else {"ok":False,"error":{"code":"EXECUTION_PREPARATION_NOT_FOUND"}}
    def create_preparation(self,payload):
        d=deepcopy(payload or {})
        required=("preparation_id","corrective_decision_id","decision_state","decision_origin","prepared_by_role","evidence_refs")
        if any(not d.get(k) for k in required):
            return {"ok":False,"error":{"code":"EXECUTION_PREPARATION_REQUIRED_FIELD_MISSING"}}
        if str(d.get("decision_state")).upper()!="APPROVED":
            return {"ok":False,"error":{"code":"APPROVED_DECISION_REQUIRED"}}
        if str(d.get("decision_origin")).upper()!="HUMAN_MANUAL":
            return {"ok":False,"error":{"code":"HUMAN_DECISION_ORIGIN_REQUIRED"}}
        pid=str(d["preparation_id"])
        if pid in self._records:
            return {"ok":False,"error":{"code":"PREPARATION_PACKET_IMMUTABLE"}}
        record={**d,"preparation_id":pid,"decision_state":"APPROVED","decision_origin":"HUMAN_MANUAL","evidence_refs":sorted(set(d.get("evidence_refs",[]))),"state":str(d.get("state","DRAFT")).upper(),"immutable":True,"execution_authorized":False,"execution_authority":"NONE","execution_performed":False}
        self._records[pid]=deepcopy(record)
        return {"ok":True,"data":deepcopy(record)}
