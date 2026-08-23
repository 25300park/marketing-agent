from copy import deepcopy
IMPACT_VERSION = "EXECUTIVE_SCENARIO_IMPACT/v1"

def project_impact(*, baseline_kpis, deltas):
    baseline = {str(x["kpi_id"]): x.get("value") for x in deepcopy(baseline_kpis or [])}
    out = []
    for kpi_id in sorted(set(baseline) | set(deltas or {})):
        base = baseline.get(kpi_id)
        delta = (deltas or {}).get(kpi_id)
        if base is None or delta is None:
            projected = None
            direction = "UNKNOWN"
        else:
            projected = base + delta
            direction = "UP" if delta > 0 else "DOWN" if delta < 0 else "FLAT"
        out.append({"kpi_id": kpi_id, "baseline": base, "delta": delta, "projected": projected, "direction": direction})
    return out
