from copy import deepcopy
class RuntimeRetryAPI:
    def __init__(self,*,retry_preparations,terminal_failures):
        self._retry={str(x.get("retry_preparation_id")):deepcopy(x) for x in (retry_preparations or []) if x.get("retry_preparation_id")}
        self._terminal={str(x.get("terminal_failure_id")):deepcopy(x) for x in (terminal_failures or []) if x.get("terminal_failure_id")}
    def get_retry_preparations(self): return {"ok":True,"data":[deepcopy(v) for _,v in sorted(self._retry.items())]}
    def get_retry_preparation(self,rid):
        r=self._retry.get(str(rid))
        return {"ok":True,"data":deepcopy(r)} if r else {"ok":False,"error":{"code":"RETRY_PREPARATION_NOT_FOUND"}}
    def get_terminal_failures(self): return {"ok":True,"data":[deepcopy(v) for _,v in sorted(self._terminal.items())]}
    def get_by_result(self,result_id):
        rows=[deepcopy(v) for v in self._retry.values() if str(v.get("runtime_result_id"))==str(result_id)]
        return {"ok":True,"data":rows}
