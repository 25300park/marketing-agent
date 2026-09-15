from copy import deepcopy
API_VERSION="EXECUTIVE_GOVERNANCE_KNOWLEDGE_API/v1"
API_ROUTES=(("GET","/api/executive/governance-knowledge"),("GET","/api/executive/governance-knowledge/<knowledge_id>"),("GET","/api/executive/governance-knowledge/summary"))

class ExecutiveGovernanceKnowledgeAPI:
    def __init__(self,read_model): self._read_model=deepcopy(read_model)
    def get_knowledge(self): return {"ok":True,"data":deepcopy(self._read_model)}
    def get_knowledge_item(self,knowledge_id):
        for item in self._read_model.get("items",[]):
            if item.get("knowledge_id")==knowledge_id: return {"ok":True,"data":deepcopy(item)}
        return {"ok":False,"error":{"code":"EXECUTIVE_GOVERNANCE_KNOWLEDGE_NOT_FOUND"}}
    def get_summary(self): return {"ok":True,"data":deepcopy(self._read_model.get("summary",{}))}
