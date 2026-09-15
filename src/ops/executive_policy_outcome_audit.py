from copy import deepcopy
AUDIT_VERSION = "EXECUTIVE_POLICY_OUTCOME_AUDIT/v1"

class PolicyOutcomeAuditLedger:
    def __init__(self): self._items={}
    def append(self, record):
        d=deepcopy(record); rid=str(d.get("audit_id") or "")
        if not rid: raise ValueError("AUDIT_ID_REQUIRED")
        if rid in self._items and self._items[rid] != d:
            raise ValueError("POLICY_OUTCOME_AUDIT_MUTATION_CONFLICT")
        self._items.setdefault(rid,d); return deepcopy(self._items[rid])
    def get(self,rid): return deepcopy(self._items.get(str(rid)))
    def list(self): return [deepcopy(v) for _,v in sorted(self._items.items())]
