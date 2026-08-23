from copy import deepcopy

class ExecutiveCorrectiveDecisionConsoleAPI:
    def __init__(self,read_model):
        self._read_model=deepcopy(read_model or {})
        self._records={str(x.get("corrective_decision_id")):deepcopy(x) for x in self._read_model.get("decisions",[]) if x.get("corrective_decision_id")}

    def get_decisions(self):
        return {"ok":True,"data":[deepcopy(v) for _,v in sorted(self._records.items())]}

    def get_summary(self):
        rows=list(self._records.values())
        return {"ok":True,"data":{
            "total_decisions":len(rows),
            "approved_decisions":sum(1 for x in rows if str(x.get("decision_state") or "").upper()=="APPROVED"),
            "rejected_decisions":sum(1 for x in rows if str(x.get("decision_state") or "").upper()=="REJECTED"),
            "deferred_decisions":sum(1 for x in rows if str(x.get("decision_state") or "").upper()=="DEFERRED"),
        }}

    def get_decision(self,corrective_decision_id):
        row=self._records.get(str(corrective_decision_id))
        return {"ok":True,"data":deepcopy(row)} if row else {"ok":False,"error":{"code":"EXECUTIVE_CORRECTIVE_DECISION_NOT_FOUND"}}

    def record_human_corrective_decision(self,payload):
        d=deepcopy(payload or {})
        required=("corrective_decision_id","original_decision_id","decision_state","decision_origin","decision_maker_role","evidence_refs")
        if any(not d.get(k) for k in required):
            return {"ok":False,"error":{"code":"CORRECTIVE_DECISION_REQUIRED_FIELD_MISSING"}}
        if str(d.get("decision_origin")).upper()!="HUMAN_MANUAL":
            return {"ok":False,"error":{"code":"CORRECTIVE_HUMAN_ORIGIN_REQUIRED"}}
        cid=str(d["corrective_decision_id"])
        if cid in self._records:
            return {"ok":False,"error":{"code":"CORRECTIVE_DECISION_RECORD_IMMUTABLE"}}
        record={**d,"corrective_decision_id":cid,"decision_state":str(d["decision_state"]).upper(),"decision_origin":"HUMAN_MANUAL","evidence_refs":sorted(set(d.get("evidence_refs",[]))),"execution_authority":"NONE","execution_instruction_created":False}
        self._records[cid]=deepcopy(record)
        return {"ok":True,"data":deepcopy(record)}
