class ExistingConnectorReadbackAdapter:
    def __init__(self,readbacks): self._readbacks=dict(readbacks or {})
    def readback(self,*,connector_ref,scope):
        if connector_ref not in self._readbacks:
            return {"resource_found":False,"provider_status":"READBACK_UNAVAILABLE","read_only":True}
        r=dict(self._readbacks[connector_ref](dict(scope or {})) or {})
        r["read_only"]=True
        r["mutation_performed"]=False
        return r
