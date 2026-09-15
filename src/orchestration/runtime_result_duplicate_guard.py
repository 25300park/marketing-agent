TERMINAL={"SUCCEEDED","FAILED","REJECTED","TIMED_OUT","CANCELLED"}
class RuntimeResultDuplicateGuard:
    def __init__(self): self._terminal=set()
    def claim(self,*,execution_context_id,dispatch_id,result_state):
        key=(str(execution_context_id),str(dispatch_id))
        if key in self._terminal:return False
        if str(result_state).upper() in TERMINAL:self._terminal.add(key)
        return True
