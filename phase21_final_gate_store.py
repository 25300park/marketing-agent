from __future__ import annotations

import json
from pathlib import Path


class FinalGateEvidenceStore:
    def __init__(self, persistence_path):
        self.persistence_path = Path(persistence_path)

    def list_evidence(self) -> list[dict]:
        if not self.persistence_path.exists():
            return []
        records = []
        for line in self.persistence_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                records.append(json.loads(line))
        return records

    def append(self, evidence: dict) -> dict:
        fingerprint = evidence.get("fingerprint")
        for record in self.list_evidence():
            if record.get("fingerprint") == fingerprint:
                return {"persisted": False, "reason": "ALREADY_PERSISTED"}

        self.persistence_path.parent.mkdir(parents=True, exist_ok=True)
        with self.persistence_path.open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(evidence, sort_keys=True, separators=(",", ":")) + "\n")
        return {"persisted": True, "reason": "APPENDED"}
