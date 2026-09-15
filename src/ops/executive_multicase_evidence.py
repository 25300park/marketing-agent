from copy import deepcopy
MULTICASE_VERSION = "EXECUTIVE_MULTICASE_EVIDENCE/v1"

def aggregate_multicase_evidence(cases):
    rows=deepcopy(cases or [])
    rows.sort(key=lambda x:str(x.get("case_id","")))
    refs=[]
    for row in rows:
        refs.extend(row.get("evidence_refs") or [])
    return {"cases":rows,"evidence_refs":sorted(set(refs))}
