TERMINAL={"APPROVED","REJECTED"}
class CEODuplicateDecisionGuard:
    def __init__(self): self._terminal=set()
    def claim(self,*,runtime_result_id,result_fingerprint,qa_gate_record_id,ceo_state):
        key=(str(runtime_result_id),str(result_fingerprint),str(qa_gate_record_id))
        if key in self._terminal:return False
        if str(ceo_state).upper() in TERMINAL:self._terminal.add(key)
        return True
