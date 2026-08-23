from copy import deepcopy
ASSUMPTION_VERSION = "EXECUTIVE_SCENARIO_ASSUMPTIONS/v1"

class AssumptionRegistry:
    def __init__(self):
        self._items = {}
    def register(self, assumption_id, payload):
        aid = str(assumption_id)
        data = deepcopy(payload)
        if aid in self._items and self._items[aid] != data:
            raise ValueError("ASSUMPTION_MUTATION_CONFLICT")
        self._items.setdefault(aid, data)
        return deepcopy(self._items[aid])
    def get(self, assumption_id):
        return deepcopy(self._items.get(str(assumption_id)))
    def list(self):
        return [{"assumption_id": k, **deepcopy(v)} for k,v in sorted(self._items.items())]
