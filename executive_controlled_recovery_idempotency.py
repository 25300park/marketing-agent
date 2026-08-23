import json,hashlib
def build_recovery_execution_key(*,authorization_id,preparation_id,recovery_type,target_id,parameters):
    raw={"authorization_id":authorization_id,"preparation_id":preparation_id,"recovery_type":str(recovery_type).upper(),"target_id":target_id,"parameters":parameters}
    return hashlib.sha256(json.dumps(raw,sort_keys=True,separators=(",",":")).encode()).hexdigest()
class RecoveryIdempotencyGuard:
    def __init__(self): self._states={}
    def claim(self,key,state):
        if self._states.get(key) in ("RUNNING","SUCCEEDED"): return False
        self._states[key]=state; return True
    def update(self,key,state): self._states[key]=state
    def get(self,key): return self._states.get(key)
