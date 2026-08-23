def verify_full_phase_regression(regressions):
    r=dict(regressions or {})
    invalid=[k for k,v in r.items() if not v]
    return {"regression_valid":bool(r) and not invalid,"invalid_regressions":sorted(invalid)}
