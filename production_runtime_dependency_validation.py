def validate_production_dependencies(**deps):
    missing=sorted(k for k,v in deps.items() if not bool(v))
    return {"dependencies_ready":not missing,"missing_dependencies":missing}
