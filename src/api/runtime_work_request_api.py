from copy import deepcopy
class RuntimeWorkRequestAPI:
    def __init__(self,rows):
        self._rows={str(x.get("runtime_request_id")):deepcopy(x) for x in (rows or []) if x.get("runtime_request_id")}
    def get_requests(self):
        return {"ok":True,"data":[deepcopy(v) for _,v in sorted(self._rows.items())]}
    def get_request(self,runtime_request_id):
        r=self._rows.get(str(runtime_request_id))
        return {"ok":True,"data":deepcopy(r)} if r else {"ok":False,"error":{"code":"RUNTIME_WORK_REQUEST_NOT_FOUND"}}
    def get_by_mapping(self,task_mapping_id):
        rows=[deepcopy(v) for v in self._rows.values() if str(v.get("source_task_mapping_id"))==str(task_mapping_id)]
        return {"ok":True,"data":rows}
