from copy import deepcopy
class RuntimePublishExecutionAPI:
    def __init__(self,rows):
        self._rows={str(x.get("publish_execution_record_id")):deepcopy(x) for x in (rows or []) if x.get("publish_execution_record_id")}
    def get_executions(self): return {"ok":True,"data":[deepcopy(v) for _,v in sorted(self._rows.items())]}
    def get_execution(self,rid):
        r=self._rows.get(str(rid))
        return {"ok":True,"data":deepcopy(r)} if r else {"ok":False,"error":{"code":"PUBLISH_EXECUTION_NOT_FOUND"}}
    def get_by_authorization(self,aid): return {"ok":True,"data":[deepcopy(v) for v in self._rows.values() if str(v.get("publish_authorization_record_id"))==str(aid)]}
    def get_by_result(self,result_id): return {"ok":True,"data":[deepcopy(v) for v in self._rows.values() if str(v.get("runtime_result_id"))==str(result_id)]}
