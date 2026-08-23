class DispatchConcurrencyGuard:
    def __init__(self): self._locks=set()
    def acquire(self,key):
        if key in self._locks:return False
        self._locks.add(key); return True
    def release(self,key): self._locks.discard(key)
