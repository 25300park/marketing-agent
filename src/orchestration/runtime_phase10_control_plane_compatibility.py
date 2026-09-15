REQUIRED_PHASES=tuple(str(i) for i in range(1,19))
def verify_cross_phase_compatibility(compatibility):
    c=dict(compatibility or {})
    invalid=[i for i in REQUIRED_PHASES if not c.get(i)]
    return {"cross_phase_compatibility_valid":not invalid,"invalid_phases":invalid}
