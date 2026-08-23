from copy import deepcopy
def build_executive_overview(**kwargs):
    r=deepcopy(kwargs)
    r["overview_state"]="READY"
    r["source_of_truth"]="CANONICAL_READ_MODELS"
    r["direct_mutation_allowed"]=False
    return r
