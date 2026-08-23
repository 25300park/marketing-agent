class DispatchIdempotencyGuard:
    def __init__(self): self._states={}
    def claim(self,key,state):
        if self._states.get(key) in ("DISPATCHED","RUNNING","SUCCEEDED"): return False
        self._states[key]=state
        return True
    def update(self,key,state): self._states[key]=state
    def get(self,key): return self._states.get(key)
