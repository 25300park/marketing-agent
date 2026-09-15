from copy import deepcopy
def adapt_phase8_kpi_read_model(src):
    d=deepcopy(src or {})
    return {
        "source_phase":"PHASE8",
        "metric_id":d.get("metric_id"),
        "name":d.get("name"),
        "current_value":d.get("current_value"),
        "previous_value":d.get("previous_value"),
        "trend":d.get("trend","UNKNOWN"),
        "health":d.get("health","UNKNOWN"),
        "freshness":d.get("freshness","UNKNOWN"),
        "confidence":d.get("confidence",0),
        "evidence_refs":sorted(set(d.get("evidence_refs",[]) or [])),
        "metric_recalculation_performed":False,
        "threshold_mutation_performed":False,
        "read_only":True,
    }
