REQUIRED_PHASES=tuple(str(i) for i in range(1,19))
def verify_phase10_inventory(phases):
    p=dict(phases or {})
    missing=[i for i in REQUIRED_PHASES if not p.get(i)]
    return {"inventory_complete":not missing,"missing_phases":missing,"phase_count":len(REQUIRED_PHASES)}
