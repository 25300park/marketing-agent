from copy import deepcopy
from executive_console_navigation import build_navigation_registry
def build_executive_console_read_model(adapted):
    d=deepcopy(adapted or {})
    advisory_count=int((d.get("advisory") or {}).get("count") or 0)
    pending=int((d.get("governance") or {}).get("pending") or 0)
    return {"navigation":build_navigation_registry(),"panels":[],"kpi":deepcopy(d.get("kpi",{})),"advisory":deepcopy(d.get("advisory",{})),"governance":deepcopy(d.get("governance",{})),"summary":{"advisory_count":advisory_count,"pending_governance":pending},"mode":"READ_ONLY"}
