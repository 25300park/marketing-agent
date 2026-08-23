import hashlib,json
from copy import deepcopy
LINEAGE_VERSION="EXECUTIVE_PORTFOLIO_LINEAGE/v1"

def bind_portfolio_lineage(*, evidence_refs, lineage_status):
    refs=sorted(set(deepcopy(evidence_refs or [])))
    status=str(lineage_status or "UNKNOWN").upper()
    payload=json.dumps({"evidence_refs":refs,"lineage_status":status},sort_keys=True,separators=(",",":"))
    return {"evidence_refs":refs,"lineage_status":status,"lineage_fingerprint":hashlib.sha256(payload.encode()).hexdigest()}
