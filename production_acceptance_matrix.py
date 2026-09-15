from src.foundations.production_acceptance_contracts import ACCEPTANCE_SCENARIOS
def evaluate_full_e2e_acceptance_matrix(results):
    missing=[s for s in ACCEPTANCE_SCENARIOS if s not in (results or {})]
    failed=[s for s in ACCEPTANCE_SCENARIOS if not bool((results or {}).get(s))]
    return {"matrix_state":"PASS" if not missing and not failed else "FAIL","missing_scenarios":missing,"failed_scenarios":failed}
