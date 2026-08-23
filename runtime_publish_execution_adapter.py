class ExistingConnectorInvocationAdapter:
    def __init__(self,connectors):
        self._connectors=dict(connectors or {})
        self._counts={}
    def invoke(self,*,connector_ref,request):
        if connector_ref not in self._connectors:
            return {"accepted":False,"provider_status":"CONNECTOR_UNAVAILABLE","invocation_count":0}
        if request.get("authorized_scope_valid") is not True:
            return {"accepted":False,"provider_status":"SCOPE_BLOCKED","invocation_count":0}
        self._counts[connector_ref]=self._counts.get(connector_ref,0)+1
        r=dict(self._connectors[connector_ref](request) or {})
        r["invocation_count"]=self._counts[connector_ref]
        return r
