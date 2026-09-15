from copy import deepcopy
class RuntimePublishPreparationAPI:
    def __init__(self,rows):
        self._rows={str(x.get("publish_preparation_id")):deepcopy(x) for x in (rows or []) if x.get("publish_preparation_id")}
    def get_preparations(self): return {"ok":True,"data":[deepcopy(v) for _,v in sorted(self._rows.items())]}
    def get_preparation(self,pid):
        r=self._rows.get(str(pid))
        return {"ok":True,"data":deepcopy(r)} if r else {"ok":False,"error":{"code":"PUBLISH_PREPARATION_NOT_FOUND"}}
    def get_by_result(self,result_id): return {"ok":True,"data":[deepcopy(v) for v in self._rows.values() if str(v.get("runtime_result_id"))==str(result_id)]}
    def get_by_publisher_gate(self,gate_id): return {"ok":True,"data":[deepcopy(v) for v in self._rows.values() if str(v.get("publisher_gate_record_id"))==str(gate_id)]}
