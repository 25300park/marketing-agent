TERMINAL={"PASS","FAIL"}
class QADuplicateEvaluationGuard:
    def __init__(self): self._terminal=set()
    def claim(self,*,runtime_result_id,result_fingerprint,qa_state):
        key=(str(runtime_result_id),str(result_fingerprint))
        if key in self._terminal:return False
        if str(qa_state).upper() in TERMINAL:self._terminal.add(key)
        return True
