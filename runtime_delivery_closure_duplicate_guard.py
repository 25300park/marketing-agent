TERMINAL={"CLOSED","ATTENTION_REQUIRED"}
class DeliveryClosureDuplicateGuard:
    def __init__(self): self._terminal=set()
    def claim(self,*,publish_execution_record_id,publish_verification_record_id,external_resource_id,closure_state):
        key=(str(publish_execution_record_id),str(publish_verification_record_id),str(external_resource_id))
        if key in self._terminal:return False
        if str(closure_state).upper() in TERMINAL:self._terminal.add(key)
        return True
