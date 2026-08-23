from copy import deepcopy
class Phase1011FinalGateAPI:
    def __init__(self,store): self._store=store
    def get_completion(self):
        rows=self._store.list()
        return {"ok":True,"data":deepcopy(rows[-1])} if rows else {"ok":False,"error":{"code":"PHASE10_11_COMPLETION_NOT_FOUND"}}
