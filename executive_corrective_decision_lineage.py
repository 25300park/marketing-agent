import hashlib,json
from copy import deepcopy
LINEAGE_VERSION="EXECUTIVE_CORRECTIVE_DECISION_LINEAGE/v1"

def bind_corrective_decision_lineage(*, evidence_refs, lineage_status):
    refs=sorted(set(deepcopy(evidence_refs or [])))
    status=str(lineage_status or "UNKNOWN").upper()
    canonical=json.dumps({"evidence_refs":refs,"lineage_status":status},sort_keys=True,separators=(",",":"))
    return {"evidence_refs":refs,"lineage_status":status,"lineage_fingerprint":hashlib.sha256(canonical.encode()).hexdigest()}
