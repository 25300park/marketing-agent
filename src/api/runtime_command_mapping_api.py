from copy import deepcopy
class RuntimeCommandMappingAPI:
    def __init__(self,rows):
        self._rows={str(x.get("task_mapping_id")):deepcopy(x) for x in (rows or []) if x.get("task_mapping_id")}
    def get_mappings(self):
        return {"ok":True,"data":[deepcopy(v) for _,v in sorted(self._rows.items())]}
    def get_mapping(self,mapping_id):
        r=self._rows.get(str(mapping_id))
        return {"ok":True,"data":deepcopy(r)} if r else {"ok":False,"error":{"code":"TASK_MAPPING_NOT_FOUND"}}
    def get_by_command(self,command_id):
        rows=[deepcopy(v) for v in self._rows.values() if str(v.get("source_command_id"))==str(command_id)]
        return {"ok":True,"data":rows}
