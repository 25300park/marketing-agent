class RuntimeControlledDispatchAPI:
    def dispatch(self,*,runtime_request_id,eligibility_decision_id):
        if not runtime_request_id or not eligibility_decision_id:
            return {"ok":False,"error":{"code":"DISPATCH_REFERENCE_REQUIRED"}}
        return {"ok":True,"accepted_fields":["runtime_request_id","eligibility_decision_id"],"payload_override_allowed":False}
