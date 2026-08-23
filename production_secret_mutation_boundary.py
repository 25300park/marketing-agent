def evaluate_secret_mutation_boundary(**actions):
    violations=sorted(k for k,v in actions.items() if bool(v))
    return {"mutation_boundary_state":"PASS" if not violations else "BLOCKED","violations":violations}
