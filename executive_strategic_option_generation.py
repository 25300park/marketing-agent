OPTION_GENERATION_VERSION = "EXECUTIVE_STRATEGIC_OPTION_GENERATION/v1"

def generate_strategic_options(*, consensus_state, success_patterns, failure_patterns):
    if consensus_state!="SUPPORTED":
        return []
    options=[]
    for idx,item in enumerate(success_patterns or [],1):
        options.append({
            "option_id":f"OPTION-{idx}",
            "basis":item.get("pattern"),
            "state":"REVIEW_ONLY",
            "execution_authority":"NONE",
        })
    if not options and not failure_patterns:
        options.append({"option_id":"OPTION-1","basis":"MAINTAIN_CURRENT","state":"REVIEW_ONLY","execution_authority":"NONE"})
    return options
