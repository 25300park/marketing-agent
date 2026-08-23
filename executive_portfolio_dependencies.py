from copy import deepcopy
DEPENDENCY_VERSION = "EXECUTIVE_PORTFOLIO_DEPENDENCIES/v1"

def build_dependency_graph(dependencies):
    graph = {}
    for item_id, deps in deepcopy(dependencies or {}).items():
        graph[str(item_id)] = sorted(set(str(x) for x in (deps or [])))
    return {k: graph[k] for k in sorted(graph)}

def has_dependency_cycle(graph):
    visiting=set(); visited=set()
    def dfs(node):
        if node in visiting: return True
        if node in visited: return False
        visiting.add(node)
        for dep in graph.get(node, []):
            if dfs(dep): return True
        visiting.remove(node); visited.add(node); return False
    return any(dfs(n) for n in graph)
