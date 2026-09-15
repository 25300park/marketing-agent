from copy import deepcopy
class RuntimeResultAPI:
    def __init__(self,rows):
        self._rows={str(x.get("runtime_result_id")):deepcopy(x) for x in (rows or []) if x.get("runtime_result_id")}
    def get_results(self): return {"ok":True,"data":[deepcopy(v) for _,v in sorted(self._rows.items())]}
    def get_result(self,result_id):
        r=self._rows.get(str(result_id))
        return {"ok":True,"data":deepcopy(r)} if r else {"ok":False,"error":{"code":"RUNTIME_RESULT_NOT_FOUND"}}
    def get_by_execution(self,execution_context_id): return {"ok":True,"data":[deepcopy(v) for v in self._rows.values() if str(v.get("execution_context_id"))==str(execution_context_id)]}
    def get_by_dispatch(self,dispatch_id): return {"ok":True,"data":[deepcopy(v) for v in self._rows.values() if str(v.get("dispatch_id"))==str(dispatch_id)]}
    def get_by_request(self,runtime_request_id): return {"ok":True,"data":[deepcopy(v) for v in self._rows.values() if str(v.get("runtime_request_id"))==str(runtime_request_id)]}
