class LiveConnectorIdempotencyGuard:
    def __init__(self): self._delivered=set()
    def can_deliver(self,key): return bool(key) and str(key) not in self._delivered
    def mark_delivered(self,key):
        if key: self._delivered.add(str(key))
