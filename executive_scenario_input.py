from copy import deepcopy
INPUT_VERSION = "EXECUTIVE_SCENARIO_INPUT/v1"

def normalize_scenario_input(payload):
    data = deepcopy(payload or {})
    if not data.get("scenario_id"):
        raise ValueError("SCENARIO_ID_REQUIRED")
    if not data.get("scenario_type"):
        raise ValueError("SCENARIO_TYPE_REQUIRED")
    assumptions = data.get("assumptions") or {}
    if not isinstance(assumptions, dict):
        raise ValueError("ASSUMPTIONS_INVALID")
    return {
        "scenario_id": str(data["scenario_id"]).strip(),
        "scenario_type": str(data["scenario_type"]).strip().upper(),
        "baseline_id": None if data.get("baseline_id") is None else str(data.get("baseline_id")).strip(),
        "assumptions": deepcopy(assumptions),
        "evidence_refs": sorted(set(data.get("evidence_refs") or [])),
    }
