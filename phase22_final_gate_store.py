import copy


class AppendOnlyPhase22FinalGateStore:
    def __init__(self):
        self._items = []

    def append(self, evidence):
        item = copy.deepcopy(dict(evidence or {}))
        fingerprint = item.get("fingerprint")

        if not fingerprint:
            return {
                "persisted": False,
                "reason": "FINAL_GATE_EVIDENCE_FINGERPRINT_REQUIRED",
            }

        for existing in self._items:
            if existing.get("fingerprint") == fingerprint:
                return {
                    "persisted": False,
                    "reason": "FINAL_GATE_EVIDENCE_ALREADY_EXISTS",
                }

        if self._items:
            return {
                "persisted": False,
                "reason": "IMMUTABLE_FINAL_GATE_EVIDENCE_CONFLICT",
            }

        self._items.append(item)
        return {
            "persisted": True,
            "reason": "FINAL_GATE_EVIDENCE_PERSISTED",
        }

    def count(self):
        return len(self._items)

    def list_evidence(self):
        return copy.deepcopy(self._items)
