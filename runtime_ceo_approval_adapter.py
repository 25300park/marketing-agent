class ExistingCEOApprovalAdapter:
    def __init__(self,*,service_ref): self.service_ref=service_ref
    def prepare_review(self,*,review_packet):
        valid=bool(self.service_ref) and bool((review_packet or {}).get("ceo_review_id"))
        return {"prepared":valid,"service_ref":self.service_ref,"human_decision_required":True,"new_approval_system_created":False}
