class PublishExecutionIdempotencyGuard:
    def __init__(self): self._executed=set()
    def can_execute(self,key): return bool(key) and str(key) not in self._executed
    def mark_executed(self,key):
        if key: self._executed.add(str(key))
