from copy import deepcopy
class RuntimeQAGateAPI:
    def __init__(self,rows):
        self._rows={str(x.get("qa_gate_record_id")):deepcopy(x) for x in (rows or []) if x.get("qa_gate_record_id")}
    def get_gates(self): return {"ok":True,"data":[deepcopy(v) for _,v in sorted(self._rows.items())]}
    def get_gate(self,gid):
        r=self._rows.get(str(gid))
        return {"ok":True,"data":deepcopy(r)} if r else {"ok":False,"error":{"code":"QA_GATE_NOT_FOUND"}}
    def get_by_result(self,result_id): return {"ok":True,"data":[deepcopy(v) for v in self._rows.values() if str(v.get("runtime_result_id"))==str(result_id)]}
    def get_by_request(self,request_id): return {"ok":True,"data":[deepcopy(v) for v in self._rows.values() if str(v.get("runtime_request_id"))==str(request_id)]}
