from copy import deepcopy
API_VERSION="EXECUTIVE_LEARNING_API/v1"
API_ROUTES=(("GET","/api/executive/learning"),("GET","/api/executive/learning/<learning_id>"),("GET","/api/executive/learning/summary"))

class ExecutiveLearningAPI:
    def __init__(self,read_model): self._read_model=deepcopy(read_model)
    def get_learning(self): return {"ok":True,"data":deepcopy(self._read_model)}
    def get_learning_item(self,learning_id):
        for item in self._read_model.get("items",[]):
            if item.get("learning_id")==learning_id: return {"ok":True,"data":deepcopy(item)}
        return {"ok":False,"error":{"code":"EXECUTIVE_LEARNING_NOT_FOUND"}}
    def get_summary(self): return {"ok":True,"data":deepcopy(self._read_model.get("summary",{}))}
