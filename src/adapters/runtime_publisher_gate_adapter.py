class ExistingPublisherGateAdapter:
    def __init__(self,services): self._services=dict(services or {})
    def evaluate(self,*,service_ref,packet):
        if service_ref not in self._services:
            return {"state":"BLOCKED","reason":"PUBLISHER_GATE_UNAVAILABLE","external_publish_performed":False}
        if packet.get("preview_only") is not True or packet.get("external_delivery_allowed") is not False:
            return {"state":"BLOCKED","reason":"PUBLISHER_POLICY_BLOCKED","external_publish_performed":False}
        r=dict(self._services[service_ref](packet) or {})
        r["external_publish_performed"]=False
        r["external_delivery_performed"]=False
        return r
