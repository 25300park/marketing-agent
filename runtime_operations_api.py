from copy import deepcopy
class RuntimeOperationsAPI:
    def __init__(self,rows):
        self._rows={str(x.get("runtime_operations_id")):deepcopy(x) for x in (rows or []) if x.get("runtime_operations_id")}
    def get_operations(self): return {"ok":True,"data":[deepcopy(v) for _,v in sorted(self._rows.items())]}
    def get_operation(self,rid):
        r=self._rows.get(str(rid)); return {"ok":True,"data":deepcopy(r)} if r else {"ok":False,"error":{"code":"RUNTIME_OPERATIONS_NOT_FOUND"}}
    def get_by_request(self,rid): return {"ok":True,"data":[deepcopy(v) for v in self._rows.values() if str(v.get("runtime_request_id"))==str(rid)]}
    def get_by_result(self,rid): return {"ok":True,"data":[deepcopy(v) for v in self._rows.values() if str(v.get("runtime_result_id"))==str(rid)]}
    def get_attention_required(self): return {"ok":True,"data":[deepcopy(v) for v in self._rows.values() if v.get("attention_required") is True]}
    def get_closed(self): return {"ok":True,"data":[deepcopy(v) for v in self._rows.values() if str(v.get("current_operational_state")).upper()=="CLOSED" or str(v.get("delivery_closure_state")).upper()=="CLOSED"]}
