from copy import deepcopy
class RuntimeExecutionContextAPI:
    def __init__(self,rows):
        self._rows={str(x.get("execution_context_id")):deepcopy(x) for x in (rows or []) if x.get("execution_context_id")}
    def get_contexts(self):
        return {"ok":True,"data":[deepcopy(v) for _,v in sorted(self._rows.items())]}
    def get_context(self,context_id):
        r=self._rows.get(str(context_id))
        return {"ok":True,"data":deepcopy(r)} if r else {"ok":False,"error":{"code":"EXECUTION_CONTEXT_NOT_FOUND"}}
    def get_by_dispatch(self,dispatch_id):
        rows=[deepcopy(v) for v in self._rows.values() if str(v.get("dispatch_id"))==str(dispatch_id)]
        return {"ok":True,"data":rows}
    def get_by_request(self,runtime_request_id):
        rows=[deepcopy(v) for v in self._rows.values() if str(v.get("runtime_request_id"))==str(runtime_request_id)]
        return {"ok":True,"data":rows}
