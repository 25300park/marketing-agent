from copy import deepcopy
class ExecutiveDashboardAPI:
    def __init__(self,read_model): self._read_model=deepcopy(read_model or {})
    def get_dashboard(self): return {"ok":True,"data":deepcopy(self._read_model)}
    def get_summary(self): return {"ok":True,"data":deepcopy(self._read_model.get("summary",{}))}
    def get_alerts(self): return {"ok":True,"data":deepcopy(self._read_model.get("alerts",[]))}
    def get_decisions(self): return {"ok":True,"data":deepcopy(self._read_model.get("decisions",[]))}
