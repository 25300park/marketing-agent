from copy import deepcopy
class ExecutiveConsoleAPI:
    def __init__(self,read_model): self._read_model=deepcopy(read_model or {})
    def get_console(self): return {"ok":True,"data":deepcopy(self._read_model)}
    def get_summary(self): return {"ok":True,"data":deepcopy(self._read_model.get("summary",{}))}
    def get_navigation(self): return {"ok":True,"data":deepcopy(self._read_model.get("navigation",[]))}
    def get_panels(self): return {"ok":True,"data":deepcopy(self._read_model.get("panels",[]))}
