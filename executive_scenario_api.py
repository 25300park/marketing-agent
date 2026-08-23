from copy import deepcopy
API_VERSION="EXECUTIVE_SCENARIO_API/v1"
API_ROUTES=(("GET","/api/executive/scenarios"),("GET","/api/executive/scenarios/<option_id>"),("GET","/api/executive/scenarios/summary"))

class ExecutiveScenarioAPI:
    def __init__(self,read_model): self._read_model=deepcopy(read_model)
    def get_scenarios(self): return {"ok":True,"data":deepcopy(self._read_model)}
    def get_scenario(self,option_id):
        for item in self._read_model.get("items",[]):
            if item.get("option_id")==option_id:
                return {"ok":True,"data":deepcopy(item)}
        return {"ok":False,"error":{"code":"EXECUTIVE_SCENARIO_NOT_FOUND"}}
    def get_summary(self): return {"ok":True,"data":deepcopy(self._read_model.get("summary",{}))}
