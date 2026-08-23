from copy import deepcopy

class ExecutiveHumanDecisionConsoleAPI:
    def __init__(self,read_model):
        self._read_model=deepcopy(read_model or {})
        self._records={str(x.get("decision_id")):deepcopy(x) for x in self._read_model.get("decisions",[]) if x.get("decision_id")}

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

    def get_decision(self,decision_id):
        row=self._records.get(str(decision_id))
        return {"ok":True,"data":deepcopy(row)} if row else {"ok":False,"error":{"code":"EXECUTIVE_HUMAN_DECISION_NOT_FOUND"}}

    def record_human_decision(self,payload):
        d=deepcopy(payload or {})
        required=("decision_id","decision_state","decision_origin","decision_maker_role","evidence_refs")
        if any(not d.get(k) for k in required):
            return {"ok":False,"error":{"code":"HUMAN_DECISION_REQUIRED_FIELD_MISSING"}}
        if str(d.get("decision_origin")).upper()!="HUMAN_MANUAL":
            return {"ok":False,"error":{"code":"HUMAN_DECISION_ORIGIN_REQUIRED"}}
        did=str(d["decision_id"])
        record={**d,"decision_id":did,"decision_state":str(d["decision_state"]).upper(),"decision_origin":"HUMAN_MANUAL","evidence_refs":sorted(set(d.get("evidence_refs",[]))),"execution_authority":"NONE","execution_instruction_created":False}
        if did in self._records:
            return {"ok":False,"error":{"code":"HUMAN_DECISION_RECORD_IMMUTABLE"}}
        self._records[did]=deepcopy(record)
        return {"ok":True,"data":deepcopy(record)}
