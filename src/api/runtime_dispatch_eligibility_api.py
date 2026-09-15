from copy import deepcopy
class RuntimeDispatchEligibilityAPI:
    def __init__(self,rows):
        self._rows={str(x.get("eligibility_decision_id")):deepcopy(x) for x in (rows or []) if x.get("eligibility_decision_id")}
    def get_decisions(self):
        return {"ok":True,"data":[deepcopy(v) for _,v in sorted(self._rows.items())]}
    def get_decision(self,decision_id):
        r=self._rows.get(str(decision_id))
        return {"ok":True,"data":deepcopy(r)} if r else {"ok":False,"error":{"code":"DISPATCH_ELIGIBILITY_NOT_FOUND"}}
    def get_by_request(self,runtime_request_id):
        rows=[deepcopy(v) for v in self._rows.values() if str(v.get("runtime_request_id"))==str(runtime_request_id)]
        return {"ok":True,"data":rows}
