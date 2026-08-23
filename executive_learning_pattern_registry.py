from copy import deepcopy
PATTERN_VERSION = "EXECUTIVE_LEARNING_PATTERN_REGISTRY/v1"

class LearningPatternRegistry:
    def __init__(self): self._items={}
    def register(self, pattern_id, payload):
        pid=str(pattern_id); data=deepcopy(payload)
        if pid in self._items and self._items[pid] != data:
            raise ValueError("LEARNING_PATTERN_MUTATION_CONFLICT")
        self._items.setdefault(pid,data); return deepcopy(self._items[pid])
    def get(self,pid): return deepcopy(self._items.get(str(pid)))
    def list(self): return [{"pattern_id":k,**deepcopy(v)} for k,v in sorted(self._items.items())]
