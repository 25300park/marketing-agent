class ExistingAgentInvocationAdapter:
    def __init__(self,services): self._services=dict(services or {})
    def invoke(self,*,service_ref,payload):
        if service_ref not in self._services:
            return {"accepted":False,"started":False,"error":"SERVICE_RESOLUTION_FAILED","new_agent_engine_created":False}
        if payload.get("mock_only") is not True or payload.get("external_delivery_allowed") is not False:
            return {"accepted":False,"started":False,"error":"DISPATCH_POLICY_BLOCKED","new_agent_engine_created":False}
        r=self._services[service_ref](payload)
        return {**dict(r or {}),"new_agent_engine_created":False}
