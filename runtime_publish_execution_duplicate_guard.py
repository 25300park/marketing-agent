class PublishExecutionDuplicateGuard:
    def __init__(self): self._executed=set()
    def claim(self,*,publish_idempotency_key,execution_state):
        key=str(publish_idempotency_key)
        if key in self._executed:return False
        if str(execution_state).upper()=="EXECUTED": self._executed.add(key)
        return True
