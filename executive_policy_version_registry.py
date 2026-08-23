from copy import deepcopy
VERSION_REGISTRY_VERSION = "EXECUTIVE_POLICY_VERSION_REGISTRY/v1"

class PolicyVersionRegistry:
    def __init__(self): self._items={}
    def register(self, policy_id, version, payload):
        key=(str(policy_id),str(version)); data=deepcopy(payload)
        if key in self._items and self._items[key] != data:
            raise ValueError("POLICY_VERSION_MUTATION_CONFLICT")
        self._items.setdefault(key,data)
        return deepcopy(self._items[key])
    def get(self, policy_id, version):
        return deepcopy(self._items.get((str(policy_id),str(version))))
    def list(self):
        return [{"policy_id":k[0],"version":k[1],**deepcopy(v)} for k,v in sorted(self._items.items())]
