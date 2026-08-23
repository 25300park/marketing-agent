def verify_human_authority_boundary(**actions):
    violations=[k for k,v in actions.items() if bool(v)]
    return {"authority_boundary_valid":not violations,"violations":sorted(violations)}
