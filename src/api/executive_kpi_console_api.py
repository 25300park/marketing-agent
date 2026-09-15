from copy import deepcopy
class ExecutiveKPIConsoleAPI:
    def __init__(self,read_model): self._read_model=deepcopy(read_model or {})
    def get_metrics(self): return {"ok":True,"data":deepcopy(self._read_model.get("metrics",[]))}
    def get_summary(self): return {"ok":True,"data":deepcopy(self._read_model.get("summary",{}))}
    def get_metric(self,metric_id):
        for item in self._read_model.get("metrics",[]):
            if item.get("metric_id")==metric_id: return {"ok":True,"data":deepcopy(item)}
        return {"ok":False,"error":{"code":"EXECUTIVE_KPI_NOT_FOUND"}}
