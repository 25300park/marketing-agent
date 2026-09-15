TERMINAL={"VERIFIED","MISMATCH"}
class PublishVerificationDuplicateGuard:
    def __init__(self): self._terminal=set()
    def claim(self,*,publish_execution_record_id,external_resource_id,verification_state):
        key=(str(publish_execution_record_id),str(external_resource_id))
        if key in self._terminal:return False
        if str(verification_state).upper() in TERMINAL:self._terminal.add(key)
        return True
