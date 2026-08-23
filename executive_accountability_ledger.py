from copy import deepcopy
LEDGER_VERSION = "EXECUTIVE_ACCOUNTABILITY_LEDGER/v1"

class AccountabilityLedger:
    def __init__(self): self._items={}
    def append(self, record):
        d=deepcopy(record); rid=str(d.get("record_id") or "")
        if not rid: raise ValueError("ACCOUNTABILITY_RECORD_ID_REQUIRED")
        if rid in self._items and self._items[rid] != d:
            raise ValueError("ACCOUNTABILITY_RECORD_MUTATION_CONFLICT")
        self._items.setdefault(rid,d)
        return deepcopy(self._items[rid])
    def get(self,rid): return deepcopy(self._items.get(str(rid)))
    def list(self): return [deepcopy(v) for _,v in sorted(self._items.items())]
