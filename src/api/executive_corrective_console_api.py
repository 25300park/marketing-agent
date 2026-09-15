from copy import deepcopy
class ExecutiveCorrectiveConsoleAPI:
    def __init__(self,read_model): self._read_model=deepcopy(read_model or {})
    def get_cases(self): return {"ok":True,"data":deepcopy(self._read_model.get("cases",[]))}
    def get_summary(self): return {"ok":True,"data":deepcopy(self._read_model.get("summary",{}))}
    def get_case(self,case_id):
        for item in self._read_model.get("cases",[]):
            if item.get("case_id")==case_id: return {"ok":True,"data":deepcopy(item)}
        return {"ok":False,"error":{"code":"EXECUTIVE_CORRECTIVE_CASE_NOT_FOUND"}}
