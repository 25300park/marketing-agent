from copy import deepcopy
class RuntimePhase10ControlPlaneAPI:
    def __init__(self,row): self._row=deepcopy(row or {})
    def get_control_plane(self): return {"ok":True,"data":deepcopy(self._row)}
    def get_status(self): return {"ok":True,"data":{"completion_state":self._row.get("completion_state"),"completion_ready":self._row.get("completion_ready")}}
    def get_evidence(self): return {"ok":True,"data":deepcopy(self._row.get("evidence",{}))}
    def get_regression(self): return {"ok":True,"data":deepcopy(self._row.get("regression",{}))}
