DEPENDENCY_CHECK_VERSION = "EXECUTIVE_DECISION_DEPENDENCY_CHECK/v1"

def evaluate_decision_dependencies(graph):
    graph={str(k):[str(x) for x in (v or [])] for k,v in (graph or {}).items()}
    visiting=set(); visited=set()
    def dfs(node):
        if node in visiting: return True
        if node in visited: return False
        visiting.add(node)
        for dep in graph.get(node,[]):
            if dfs(dep): return True
        visiting.remove(node); visited.add(node); return False
    cycle=any(dfs(n) for n in graph)
    return {"dependency_state":"BLOCKED" if cycle else "VALIDATED","cycle_detected":cycle}
