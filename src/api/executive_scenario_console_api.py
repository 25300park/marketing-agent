from copy import deepcopy
class ExecutiveScenarioConsoleAPI:
    def __init__(self,read_model): self._read_model=deepcopy(read_model or {})
    def get_scenarios(self): return {"ok":True,"data":deepcopy(self._read_model.get("scenarios",[]))}
    def get_summary(self): return {"ok":True,"data":deepcopy(self._read_model.get("summary",{}))}
    def get_scenario(self,scenario_id):
        for item in self._read_model.get("scenarios",[]):
            if item.get("scenario_id")==scenario_id: return {"ok":True,"data":deepcopy(item)}
        return {"ok":False,"error":{"code":"EXECUTIVE_SCENARIO_NOT_FOUND"}}
