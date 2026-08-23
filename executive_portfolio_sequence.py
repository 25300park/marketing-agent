SEQUENCE_VERSION = "EXECUTIVE_PORTFOLIO_SEQUENCE/v1"

def sequence_items(items, dependency_graph):
    remaining={x["item_id"]:dict(x) for x in items or []}
    done=set(); result=[]
    while remaining:
        ready=sorted([k for k in remaining if set(dependency_graph.get(k,[])).issubset(done)])
        if not ready:
            raise ValueError("PORTFOLIO_DEPENDENCY_CYCLE_OR_MISSING")
        for k in ready:
            result.append(remaining.pop(k)); done.add(k)
    for i,x in enumerate(result,1): x["sequence"]=i
    return result
