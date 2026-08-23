class ControlledDispatchIdempotency:
    def __init__(self): self._states={}
    def claim(self,key):
        if self._states.get(key) in ("ACCEPTED","RUNNING","SUCCEEDED"): return False
        self._states[key]="PENDING"; return True
    def update(self,key,state): self._states[key]=state
    def get(self,key): return self._states.get(key)
