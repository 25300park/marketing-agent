from copy import deepcopy
def build_runtime_result_record(**kwargs):
    r=deepcopy(kwargs)
    r["output_artifact_refs"]=sorted(set(r.get("output_artifact_refs",[]) or []))
    r["output_evidence_refs"]=sorted(set(r.get("output_evidence_refs",[]) or []))
    r["result_state"]=str(r.get("result_state","UNKNOWN")).upper()
    r["immutable"]=True
    r["external_delivery_performed"]=False
    r["mutation_allowed"]=False
    return r
