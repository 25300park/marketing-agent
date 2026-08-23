class ExistingQAInvocationAdapter:
    def __init__(self,services): self._services=dict(services or {})
    def invoke(self,*,service_ref,packet):
        if service_ref not in self._services:
            return {"state":"BLOCKED","reason":"QA_SERVICE_UNAVAILABLE","new_qa_engine_created":False}
        if packet.get("mock_only") is not True or packet.get("external_delivery_allowed") is not False:
            return {"state":"BLOCKED","reason":"QA_POLICY_BLOCKED","new_qa_engine_created":False}
        r=dict(self._services[service_ref](packet) or {})
        r["new_qa_engine_created"]=False
        return r
