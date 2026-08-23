TERMINAL={"PUBLISH_READY","BLOCKED"}
class PublisherDuplicateEvaluationGuard:
    def __init__(self): self._terminal=set()
    def claim(self,*,runtime_result_id,result_fingerprint,qa_gate_record_id,ceo_approval_record_id,publisher_state):
        key=(str(runtime_result_id),str(result_fingerprint),str(qa_gate_record_id),str(ceo_approval_record_id))
        if key in self._terminal:return False
        if str(publisher_state).upper() in TERMINAL:self._terminal.add(key)
        return True
