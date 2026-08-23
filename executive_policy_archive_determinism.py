import hashlib,json
from copy import deepcopy
DETERMINISM_VERSION="EXECUTIVE_POLICY_ARCHIVE_DETERMINISM/v1"

def _norm(v,key=None):
    if isinstance(v,dict): return {str(k):_norm(c,str(k)) for k,c in sorted(v.items(),key=lambda x:str(x[0]))}
    if isinstance(v,list):
        vals=[_norm(x,key) for x in v]
        return sorted(set(vals)) if key in ("evidence_refs","knowledge_refs","source_refs") else vals
    return v

def canonicalize_archive(payload): return json.dumps(_norm(deepcopy(payload)),sort_keys=True,separators=(",",":"),ensure_ascii=False)
def build_archive_fingerprint(payload): return hashlib.sha256(canonicalize_archive(payload).encode()).hexdigest()
