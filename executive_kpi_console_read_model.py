from copy import deepcopy
def build_kpi_console_read_model(aggregated):
    d=deepcopy(aggregated or {})
    return {
        "metrics":deepcopy(d.get("metrics",[])),
        "summary":deepcopy(d.get("summary",{})),
        "mode":"READ_ONLY",
        "business_state_mutation":False,
        "metric_recalculation_performed":False,
        "threshold_mutation_performed":False,
        "execution_authority":"NONE",
    }
